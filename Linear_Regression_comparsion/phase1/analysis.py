"""Reproducible early-cycle feature extraction and linear-model comparisons."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import skew, kurtosis
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LinearRegression, Lasso, LassoCV
from sklearn.model_selection import KFold, cross_val_predict, GridSearchCV
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIG = HERE / 'figures'
FIG.mkdir(exist_ok=True)
RNG = 42
META = ['cell_id', 'barcode', 'paper_split', 'cycle_life']

def _slope(x):
    x = x.dropna()
    return np.polyfit(x.index.to_numpy(dtype=float), x.to_numpy(dtype=float), 1)[0] if len(x) >= 5 else np.nan

def _summary_features(path):
    s = pd.read_csv(path).set_index('cycle_index').sort_index()
    s = s.loc[10:100].copy()
    out, dictionary = {}, []
    sources = {
        'discharge_capacity': ('capacity', 'Ah'), 'charge_capacity': ('capacity', 'Ah'),
        'dc_internal_resistance': ('resistance', 'ohm'),
        'temperature_average': ('temperature', 'deg C'),
        'temperature_maximum': ('temperature', 'deg C'),
        'temperature_minimum': ('temperature', 'deg C'),
        'charge_duration': ('charging_time', 's'),
        'discharge_energy': ('voltage_energy', 'Wh'),
        'charge_energy': ('voltage_energy', 'Wh'),
        'time_temperature_integrated': ('temperature', 'deg C*s'),
    }
    for raw, (group, unit) in sources.items():
        x = pd.to_numeric(s[raw], errors='coerce').replace([np.inf, -np.inf], np.nan)
        if raw in ('charge_duration', 'dc_internal_resistance', 'charge_capacity', 'discharge_capacity', 'charge_energy', 'discharge_energy'):
            x = x.where(x > 0)
        for suffix, value, formula in [
            ('10', x.get(10, np.nan), 'x(10)'), ('50', x.get(50, np.nan), 'x(50)'),
            ('100', x.get(100, np.nan), 'x(100)'), ('mean', x.mean(), 'mean[x(10:100)]'),
            ('std', x.std(), 'sample SD[x(10:100)]'),
            ('delta', x.get(100, np.nan)-x.get(10, np.nan), 'x(100)-x(10)'),
            ('slope', _slope(x), 'OLS slope of x versus cycle 10:100')]:
            name = f'{raw}_{suffix}'
            out[name] = value
            dictionary.append((name, group, raw, formula, unit, '10-100'))
    qd, qc = s['discharge_capacity'], s['charge_capacity']
    eff = (qd / qc).where((qc > 0) & (qd > 0) & (qd / qc < 1.2))
    en = (s['discharge_energy'] / s['charge_energy']).where(s['charge_energy'] > 0)
    extra = [
        ('coulombic_efficiency_mean', 'efficiency', 'Qdischarge/Qcharge', eff.mean(), 'mean(Qd/Qc)', 'ratio'),
        ('coulombic_efficiency_min', 'efficiency', 'Qdischarge/Qcharge', eff.min(), 'min(Qd/Qc)', 'ratio'),
        ('coulombic_efficiency_slope', 'efficiency', 'Qdischarge/Qcharge', _slope(eff), 'OLS slope', 'ratio/cycle'),
        ('irreversible_capacity_sum', 'efficiency', 'Qcharge-Qdischarge', (qc-qd).sum(min_count=1), 'sum(Qc-Qd)', 'Ah'),
        ('energy_efficiency_mean', 'voltage_energy', 'discharge_energy/charge_energy', en.mean(), 'mean(Ed/Ec)', 'ratio'),
        ('discharge_mean_voltage', 'voltage_energy', 'discharge_energy/discharge_capacity', (s['discharge_energy']/qd).mean(), 'mean(Ed/Qd)', 'V'),
        ('discharge_retention', 'capacity', 'discharge_capacity', qd.get(100, np.nan)/qd.get(10, np.nan), 'Qd(100)/Qd(10)', 'ratio'),
    ]
    for name, group, raw, value, formula, unit in extra:
        out[name] = value
        dictionary.append((name, group, raw, formula, unit, '10-100'))
    return out, dictionary

def _curve_features(path):
    # CSVs are cycle-major with 1000 points per step. Read only cycles <=100.
    chunks = []
    for c in pd.read_csv(path, usecols=['cycle_index','step_type','voltage','discharge_capacity','current','temperature'], chunksize=100000):
        latest_cycle = c.cycle_index.max()
        c = c[c.cycle_index.isin([10, 100]) & c.step_type.eq('discharge')]
        if len(c): chunks.append(c)
        if latest_cycle > 100:
            break
    if not chunks: return {}, []
    curve = pd.concat(chunks)
    curves = {}
    grid = np.linspace(2.8, 3.5, 300)
    for k in (10, 100):
        c = curve[curve.cycle_index.eq(k)].sort_values('voltage')
        c = c.groupby('voltage', as_index=False).mean(numeric_only=True)
        if len(c) < 100 or c.voltage.min() > 2.8 or c.voltage.max() < 3.5:
            return {}, []
        curves[k] = np.interp(grid, c.voltage, c.discharge_capacity)
    d = curves[100] - curves[10]
    vals = {'delta_q_log_variance_recomputed': np.log10(np.var(d, ddof=0)) if np.var(d)>0 else np.nan,
            'delta_q_mean': np.mean(d), 'delta_q_median': np.median(d),
            'delta_q_min': np.min(d), 'delta_q_max': np.max(d),
            'delta_q_std': np.std(d), 'delta_q_skew': skew(d),
            'delta_q_kurtosis': kurtosis(d),
            'delta_q_iqr': np.subtract(*np.percentile(d, [75,25])),
            'delta_q_rms': np.sqrt(np.mean(d*d)),
            'delta_q_mean_abs': np.mean(np.abs(d)),
            'delta_q_abs_integral': np.trapezoid(np.abs(d), grid),
            'delta_q_low_voltage_mean': np.mean(d[grid<3.1]),
            'delta_q_high_voltage_mean': np.mean(d[grid>=3.1])}
    dictionary = [(name, 'discharge_curve', 'discharge_capacity vs voltage',
                   name.replace('delta_q_', '') + ' of Qd(100,V)-Qd(10,V) on 2.8-3.5 V grid',
                   'Ah' if 'variance' not in name else 'log10(Ah^2)', '10,100') for name in vals]
    return vals, dictionary

def engineer():
    base = pd.read_csv(ROOT/'cell_features_batch1.csv')
    assert base.cell_id.is_unique
    records, definitions = [], []
    for row in base.itertuples(index=False):
        stem = row.cell_id
        s, sd = _summary_features(ROOT/'summary_csv'/f'{stem}_structure_summary.csv')
        c, cd = _curve_features(ROOT/'curve_csv'/f'{stem}_structure_curves.csv')
        records.append({'cell_id':stem, **s, **c})
        definitions.extend(sd+cd)
    data = base[META+['log_variance']].merge(pd.DataFrame(records), on='cell_id', validate='one_to_one')
    data = data.replace([np.inf,-np.inf], np.nan)
    data.to_csv(HERE/'comprehensive_battery_features.csv', index=False)
    definitions.append(('log_variance','discharge_curve','existing Qdlin cycle 10 and 100','log10 population variance of Qd(100,V)-Qd(10,V)','log10(Ah^2)','10,100'))
    d = pd.DataFrame(sorted(set(definitions)),columns=['feature_name','physical_category','original_raw_variable','mathematical_definition','physical_units','cycle_interval'])
    d['feature_extraction_method'] = np.where(d.feature_name.eq('log_variance'),'existing original extraction','derived from early summary or curve CSV')
    d['electrochemical_significance'] = d.physical_category.map({'capacity':'capacity fade','resistance':'ohmic growth','temperature':'thermal response','charging_time':'charging behavior','efficiency':'irreversible loss','voltage_energy':'voltage and energy response','discharge_curve':'shape change'})
    d['missing_value_percentage'] = d.feature_name.map(data.isna().mean()).mul(100)
    d['known_limitations'] = np.where(d.physical_category.eq('discharge_curve'),'interpolated curves; point dependence','summary values; cycle 0-9 excluded')
    d['variable_type'] = np.where(d.feature_name.str.endswith(('10','50','100')),'measured cycle summary','derived statistic')
    d.to_csv(HERE/'feature_dictionary.csv',index=False)
    return data,d

def get_data():
    return pd.read_csv(HERE/'comprehensive_battery_features.csv')

def lasso_pipeline(alpha=None):
    base=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),Lasso(max_iter=30000))
    if alpha is not None:
        base.set_params(lasso__alpha=alpha)
        return base
    return GridSearchCV(base,{'lasso__alpha':np.logspace(-4,0,40)},cv=5,scoring='neg_mean_squared_error',refit=True)

def metrics(y, p):
    actual, predicted = 10**np.asarray(y), 10**np.asarray(p)
    return {'r2_log':r2_score(y,p), 'r2_cycles':r2_score(actual,predicted),
            'rmse_cycles':np.sqrt(mean_squared_error(actual,predicted)),
            'mae_cycles':mean_absolute_error(actual,predicted),
            'mape_percent':100*np.mean(np.abs((actual-predicted)/actual))}

def model_analysis():
    data=get_data(); dictionary=pd.read_csv(HERE/'feature_dictionary.csv')
    train=data.paper_split.eq('Train'); y=np.log10(data.cycle_life)
    groups={g:list(d.feature_name) for g,d in dictionary.groupby('physical_category')}
    groups['baseline']=['log_variance']
    groups['all_measured']=list(dictionary.feature_name)
    groups['capacity_plus_resistance']=groups['capacity']+groups['resistance']
    cv=KFold(5,shuffle=True,random_state=RNG)
    results=[]; predictions=[]; selected=[]
    for label, cols in groups.items():
        cols=[c for c in dict.fromkeys(cols) if c in data and data.loc[train,c].notna().sum()>=20 and data.loc[train,c].nunique()>1]
        if not cols: continue
        x=data[cols]
        pipe=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LinearRegression()) if label=='baseline' else lasso_pipeline()
        oof=cross_val_predict(pipe,x.loc[train],y.loc[train],cv=cv)
        pipe.fit(x.loc[train],y.loc[train])
        for subset in ['Train','Prim. Test','Sec. test']:
            mask=data.paper_split.eq(subset)
            pred=pipe.predict(x.loc[mask])
            row={'model':label,'cohort':subset,'n':int(mask.sum()),'cv_rmse_log':np.sqrt(mean_squared_error(y.loc[train],oof)),'cv_mae_log':mean_absolute_error(y.loc[train],oof),'cv_r2_log':r2_score(y.loc[train],oof),**metrics(y.loc[mask],pred)}
            if subset=='Train' and label=='baseline': row['train_adjusted_r2']=1-(1-row['r2_log'])*(mask.sum()-1)/(mask.sum()-2)
            results.append(row)
            for cid, actual, p in zip(data.loc[mask,'cell_id'],data.loc[mask,'cycle_life'],pred):
                predictions.append({'model':label,'cohort':subset,'cell_id':cid,'actual_cycles':actual,'predicted_cycles':10**p,'error_cycles':10**p-actual})
        if label!='baseline':
            coefs=pipe.best_estimator_[-1].coef_
            selected.extend({'model':label,'feature':col,'standardized_coefficient':coef,'selected':abs(coef)>1e-8} for col,coef in zip(cols,coefs))
    comparison=pd.DataFrame(results); comparison.to_csv(HERE/'model_comparison.csv',index=False)
    pd.DataFrame(predictions).to_csv(HERE/'per_battery_predictions.csv',index=False)
    pd.DataFrame(selected).to_csv(HERE/'selected_features.csv',index=False)
    ablation=comparison[comparison.cohort.eq('Train')][['model','cv_rmse_log','cv_mae_log','cv_r2_log']]
    ablation.to_csv(HERE/'feature_group_ablation.csv',index=False)
    # Tune within each bootstrap sample: frequencies describe training-data stability.
    cols=groups['all_measured']; x=data.loc[train,cols]; yy=y.loc[train].to_numpy()
    rng=np.random.default_rng(RNG); stability=[]
    for repeat in range(20):
        idx=rng.integers(0,len(x),len(x)); p=lasso_pipeline(); p.fit(x.iloc[idx],yy[idx])
        stability.extend({'repeat':repeat,'feature':c,'coefficient':v,'selected':abs(v)>1e-8} for c,v in zip(cols,p.best_estimator_[-1].coef_))
    pd.DataFrame(stability).to_csv(HERE/'feature_selection_stability.csv',index=False)
    return comparison

def forward_adjusted_r2():
    """Small OLS subset; feature ranking and selection repeated inside each CV fold."""
    data=get_data(); dictionary=pd.read_csv(HERE/'feature_dictionary.csv')
    candidate=[c for c in dictionary.feature_name if c in data and c!='delta_q_log_variance_recomputed']
    train=data.paper_split.eq('Train'); y=np.log10(data.cycle_life)
    def select(x,y,max_features=4):
        # Screening is part of the workflow and is repeated in every fold.
        ranked=x.corrwith(pd.Series(y,index=x.index)).abs().sort_values(ascending=False).head(12).index.tolist()
        chosen=[]; history=[]; best=-np.inf
        for step in range(max_features):
            options=[]
            for col in ranked:
                if col in chosen: continue
                cols=chosen+[col]; xx=x[cols].fillna(x[cols].median())
                arr=np.column_stack([np.ones(len(xx)),xx.to_numpy()])
                if np.linalg.matrix_rank(arr)<len(cols)+1 or len(xx)<=len(cols)+1: continue
                fitted=LinearRegression().fit(xx,y); r2=fitted.score(xx,y)
                adj=1-(1-r2)*(len(xx)-1)/(len(xx)-len(cols)-1)
                options.append((adj,col))
            if not options: break
            score,col=max(options)
            if score<=best+1e-10: break
            chosen.append(col); history.append({'step':len(chosen),'feature':col,'adjusted_r2':score,'gain':score-best if np.isfinite(best) else np.nan}); best=score
        return chosen,history
    x=data[candidate]; chosen,history=select(x.loc[train],y.loc[train])
    if not chosen: raise ValueError('No full-rank OLS subset')
    pd.DataFrame(history).to_csv(HERE/'adjusted_r2_selection.csv',index=False)
    cv=KFold(5,shuffle=True,random_state=RNG); oof=np.empty(train.sum()); xt=x.loc[train].reset_index(drop=True); yt=y.loc[train].reset_index(drop=True)
    for a,b in cv.split(xt):
        fold_cols,_=select(xt.iloc[a],yt.iloc[a]); median=xt.iloc[a][fold_cols].median()
        fit=LinearRegression().fit(xt.iloc[a][fold_cols].fillna(median),yt.iloc[a])
        oof[b]=fit.predict(xt.iloc[b][fold_cols].fillna(median))
    median=x.loc[train,chosen].median(); fit=LinearRegression().fit(x.loc[train,chosen].fillna(median),y.loc[train])
    rows=[]
    for cohort in ['Train','Prim. Test','Sec. test']:
        mask=data.paper_split.eq(cohort); pred=fit.predict(x.loc[mask,chosen].fillna(median))
        rows.append({'model':'adjusted_r2_forward_ols','cohort':cohort,'n':int(mask.sum()),'cv_rmse_log':np.sqrt(mean_squared_error(y.loc[train],oof)),'cv_mae_log':mean_absolute_error(y.loc[train],oof),'cv_r2_log':r2_score(y.loc[train],oof),**metrics(y.loc[mask],pred),'train_adjusted_r2':history[-1]['adjusted_r2']})
    return pd.DataFrame(rows),pd.DataFrame(history)
