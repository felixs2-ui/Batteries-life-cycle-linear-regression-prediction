# Phase 4D.3 v2 | Attia Batch 9 external transfer

## Result

Cycle RMSE was **94.28 cycles for A** and **98.37 cycles for B**.
B had higher RMSE in this cohort (B − A **+4.09 cycles**, relative improvement
**-4.34%**). The paired, policy-stratified battery bootstrap 95% interval was
**[-8.29, +14.67] cycles** and includes zero.
The policy-cluster interval was **[-12.57, +19.47] cycles**
and includes zero.

## Endpoint audit

The cohort contains 45 MAT rows and 45 eligible early feature
records. Both models evaluated the same 45 observed cells.
There were 0 right-censored and
0 unresolved endpoints. The protocol endpoint was the
first finite positive summary capacity strictly below 0.88 Ah after a valid capacity at or above
0.88 Ah. Labels remained MAT-native. A recovery above threshold preserves the first crossing.
The author lifetime served as an audit reference. The protocol endpoint matched it for
43 cells, with differences spanning -217 to
+0 cycles among observed endpoints.

Mismatched label and summary lengths occurred at zero-based MAT rows [31].
For row 31, all 833 labeled capacities matched their paired trace maxima
exactly (max absolute difference 0 Ah). A one-entry
leading offset disagreed at 831.0 positions. The unique extra entry
is the unlabeled 0.0 Ah at summary index 833 (zero-based).
The first crossing was retained label 560
(0.87812930 Ah). The preceding valid capacity was
0.88033611 Ah at label 559.
The author value was 560.

Raw zero or invalid capacities occurred at rows [31]. There were
0 first-cycle zeros and
0 cells with gaps in retained labels.
Post-crossing recoveries were recorded for 2 cells. Interruption and replacement
information in the table comes from the archived Phase 4C.1 portal crosswalk. The MAT retained
label sequence cannot independently establish wall-clock continuity. Channels 45 and 48 are
the documented interrupted records. They crossed at retained labels 1056 and 872 and returned
above threshold on their next retained cycles. The author lifetimes of 1166 and 1089 coincide
with later below-threshold observations. The strict first-crossing rule retains both cells and
uses their earlier crossings. This choice follows the endpoint protocol regardless of either
model's error.

| mat_row | barcode | channel | n_cycle_labels | n_summary_qdischarge | n_qd_traces | raw_zero_summary_indices | invalid_capacity_labels | missing_cycle_labels | first_crossing_cycle | crossing_capacity_ah | recovery_cycles | endpoint_status | author_cycle_life | endpoint_minus_author | portal_event |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | EL150800769633 | 10 | 983 | 983 | 983 |  |  |  | 857 | 0.87955 |  | observed | 857 | 0 | no special event stated in Batch 9 summary |
| 1 | EL150800770294 | 11 | 862 | 862 | 862 |  |  |  | 761 | 0.879628 |  | observed | 761 | 0 | no special event stated in Batch 9 summary |
| 2 | EL150800768005 | 12 | 785 | 785 | 785 |  |  |  | 743 | 0.879432 |  | observed | 743 | 0 | no special event stated in Batch 9 summary |
| 3 | EL150800767995 | 13 | 912 | 912 | 912 |  |  |  | 778 | 0.878517 |  | observed | 778 | 0 | no special event stated in Batch 9 summary |
| 4 | EL150800767970 | 14 | 913 | 913 | 913 |  |  |  | 657 | 0.879756 |  | observed | 657 | 0 | no special event stated in Batch 9 summary |
| 5 | EL150800767943 | 15 | 1068 | 1068 | 1068 |  |  |  | 914 | 0.879052 |  | observed | 914 | 0 | no special event stated in Batch 9 summary |
| 6 | EL150800767941 | 16 | 778 | 778 | 778 |  |  |  | 707 | 0.879401 |  | observed | 707 | 0 | no special event stated in Batch 9 summary |
| 7 | EL150800767959 | 17 | 563 | 563 | 563 |  |  |  | 530 | 0.879686 |  | observed | 530 | 0 | no special event stated in Batch 9 summary |
| 8 | EL150800767930 | 18 | 719 | 719 | 719 |  |  |  | 678 | 0.878898 |  | observed | 678 | 0 | no special event stated in Batch 9 summary |
| 9 | EL150800716817 | 19 | 530 | 530 | 530 |  |  |  | 443 | 0.878733 |  | observed | 443 | 0 | no special event stated in Batch 9 summary |
| 10 | EL150800769570 | 1 | 1083 | 1083 | 1083 |  |  |  | 873 | 0.879753 |  | observed | 873 | 0 | no special event stated in Batch 9 summary |
| 11 | EL150800769461 | 20 | 931 | 931 | 931 |  |  |  | 864 | 0.879639 |  | observed | 864 | 0 | no special event stated in Batch 9 summary |
| 12 | EL150800769428 | 21 | 899 | 899 | 899 |  |  |  | 819 | 0.879708 |  | observed | 819 | 0 | no special event stated in Batch 9 summary |
| 13 | EL150800769455 | 22 | 870 | 870 | 870 |  |  |  | 772 | 0.879684 |  | observed | 772 | 0 | no special event stated in Batch 9 summary |
| 14 | EL150800769457 | 23 | 768 | 768 | 768 |  |  |  | 608 | 0.879837 |  | observed | 608 | 0 | no special event stated in Batch 9 summary |
| 15 | EL150800769471 | 24 | 872 | 872 | 872 |  |  |  | 676 | 0.879533 |  | observed | 676 | 0 | no special event stated in Batch 9 summary |
| 16 | EL150800769429 | 25 | 984 | 984 | 984 |  |  |  | 910 | 0.87959 |  | observed | 910 | 0 | no special event stated in Batch 9 summary |
| 17 | EL150800769470 | 26 | 931 | 931 | 931 |  |  |  | 828 | 0.879977 |  | observed | 828 | 0 | no special event stated in Batch 9 summary |
| 18 | EL150800768021 | 27 | 1058 | 1058 | 1058 |  |  |  | 907 | 0.879217 |  | observed | 907 | 0 | no special event stated in Batch 9 summary |
| 19 | EL150800768014 | 28 | 1112 | 1112 | 1112 |  |  |  | 992 | 0.879712 |  | observed | 992 | 0 | no special event stated in Batch 9 summary |
| 20 | EL150800767925 | 29 | 805 | 805 | 805 |  |  |  | 748 | 0.879796 |  | observed | 748 | 0 | no special event stated in Batch 9 summary |
| 21 | EL150800767228 | 2 | 904 | 904 | 904 |  |  |  | 774 | 0.879552 |  | observed | 774 | 0 | no special event stated in Batch 9 summary |
| 22 | EL150800767181 | 30 | 746 | 746 | 746 |  |  |  | 672 | 0.878563 |  | observed | 672 | 0 | no special event stated in Batch 9 summary |
| 23 | EL150800768023 | 31 | 1095 | 1095 | 1095 |  |  |  | 1039 | 0.879687 |  | observed | 1039 | 0 | no special event stated in Batch 9 summary |
| 24 | EL150800767958 | 32 | 1116 | 1116 | 1116 |  |  |  | 989 | 0.878999 |  | observed | 989 | 0 | no special event stated in Batch 9 summary |
| 25 | EL150800768020 | 33 | 568 | 568 | 568 |  |  |  | 454 | 0.879861 |  | observed | 454 | 0 | no special event stated in Batch 9 summary |
| 26 | EL150800767979 | 34 | 580 | 580 | 580 |  |  |  | 477 | 0.877352 |  | observed | 477 | 0 | no special event stated in Batch 9 summary |
| 27 | EL150800719444 | 35 | 564 | 564 | 564 |  |  |  | 501 | 0.878295 |  | observed | 501 | 0 | no special event stated in Batch 9 summary |
| 28 | EL150800719247 | 36 | 883 | 883 | 883 |  |  |  | 829 | 0.878818 |  | observed | 829 | 0 | no special event stated in Batch 9 summary |
| 29 | EL150800769645 | 37 | 957 | 957 | 957 |  |  |  | 888 | 0.879301 |  | observed | 888 | 0 | no special event stated in Batch 9 summary |
| 30 | EL150800769644 | 38 | 720 | 720 | 720 |  |  |  | 616 | 0.879265 |  | observed | 616 | 0 | no special event stated in Batch 9 summary |
| 31 | EL150800769574 | 39 | 833 | 834 | 833 | 833 |  |  | 560 | 0.878129 |  | observed | 560 | 0 | no special event stated in Batch 9 summary |
| 32 | EL150800769396 | 3 | 840 | 840 | 840 |  |  |  | 755 | 0.878477 |  | observed | 755 | 0 | no special event stated in Batch 9 summary |
| 33 | EL150800769460 | 40 | 531 | 531 | 531 |  |  |  | 506 | 0.879125 |  | observed | 506 | 0 | no special event stated in Batch 9 summary |
| 34 | EL150800769604 | 41 | 998 | 998 | 998 |  |  |  | 892 | 0.879077 |  | observed | 892 | 0 | no special event stated in Batch 9 summary |
| 35 | EL150800769458 | 42 | 1132 | 1132 | 1132 |  |  |  | 1082 | 0.878539 |  | observed | 1082 | 0 | no special event stated in Batch 9 summary |
| 36 | EL150800769427 | 43 | 714 | 714 | 714 |  |  |  | 600 | 0.879685 |  | observed | 600 | 0 | no special event stated in Batch 9 summary |
| 37 | EL150800769468 | 44 | 1006 | 1006 | 1006 |  |  |  | 864 | 0.879614 |  | observed | 864 | 0 | no special event stated in Batch 9 summary |
| 38 | EL150800769426 | 45 | 1231 | 1231 | 1231 |  |  |  | 1056 | 0.866401 | 1057;1058;1059;1060;1061;1062;1063;1064;1065;1066;1067;1068;1069;1070;1071;1072;1073;1074;1075;1076;1077;1078;1079;1080;1081;1082;1083;1084;1085;1086;1087;1088;1089;1090;1091;1092;1093;1094;1095;1096;1098;1099;1100;1101;1102;1103;1104;1105;1106;1107;1108;1109;1110;1111;1112;1113;1114;1115;1116;1117;1118;1119;1120;1121;1122;1123;1124;1125;1126;1127;1128;1129;1130;1131;1132;1133;1134;1135;1136;1137;1138;1139;1140;1141;1142;1143;1144;1145;1146;1147;1148;1149;1150;1151;1152;1153;1154;1155;1156;1157;1158;1159;1160;1161;1162;1163;1164;1165 | observed | 1166 | -110 | portal reports interruption |
| 39 | EL150800767945 | 47 | 762 | 762 | 762 |  |  |  | 739 | 0.879557 |  | observed | 739 | 0 | no special event stated in Batch 9 summary |
| 40 | EL150800769414 | 48 | 1123 | 1123 | 1123 |  |  |  | 872 | 0.864984 | 873;874;875;876;877;878;879;880;881;882;883;884;885;886;887;888;889;890;891;892;893;894;895;896;897;898;899;900;901;902;903;904;905;906;907;908;910;911;912;913;914;915;916;917;918;919;920;921;922;923;924;925;926;927;928;929;930;931;932;933;934;935;936;937;938;939;940;941;942;943;944;945;946;947;948;949;950;951;952;953;954;955;956;957;958;959;960;961;962;963;964;965;966;967;968;969;970;971;972;973;974;975;976;977;978;979;980;981;982;983;984;985;986;987;988;989;990;991;992;993;994;995;996;997;998;999;1000;1001;1002;1003;1004;1005;1006;1007;1008;1009;1010;1011;1012;1013;1014;1015;1016;1017;1018;1019;1020;1021;1022;1023;1024;1025;1026;1027;1028;1029;1030;1031;1032;1033;1034;1035;1036;1037;1038;1039;1040;1041;1042;1043;1044;1045;1046;1047;1048;1049;1050;1051;1052;1053;1054;1055;1056;1057;1058;1059;1060;1061;1062;1063;1064;1065;1066;1067;1068;1069;1070;1071;1072;1073;1074;1075;1076;1077;1078;1079;1080;1081;1082;1083;1084;1085;1086;1087;1088 | observed | 1089 | -217 | portal reports successful replacement and interruption |
| 41 | EL150800767197 | 6 | 998 | 998 | 998 |  |  |  | 837 | 0.878762 |  | observed | 837 | 0 | no special event stated in Batch 9 summary |
| 42 | EL150800767966 | 7 | 916 | 916 | 916 |  |  |  | 775 | 0.879325 |  | observed | 775 | 0 | no special event stated in Batch 9 summary |
| 43 | EL150800767956 | 8 | 952 | 952 | 952 |  |  |  | 751 | 0.879513 |  | observed | 751 | 0 | no special event stated in Batch 9 summary |
| 44 | EL150800767976 | 9 | 1078 | 1078 | 1078 |  |  |  | 943 | 0.87978 |  | observed | 943 | 0 | no special event stated in Batch 9 summary |

## Absolute accuracy and incremental value

The frozen 43-cell Batch 2 models were applied directly on the log10 scale and converted with
10 raised to the predicted log10 lifetime. Cycle RMSE emphasizes larger misses. Cycle MAE reports
the mean absolute miss in cycles. Bias averages signed prediction errors, so opposite errors
can cancel. Negative bias indicates underprediction. MAPE is mean absolute percent error.
Log errors describe multiplicative misses, so 0.1 log10 units corresponds to a factor of about
1.26. R² evaluates predictions against the observed cohort mean and may be negative on external data.

The comparison column is B − A except relative RMSE improvement, which is (A − B)/A as a fraction.
For error metrics smaller values indicate better accuracy, for R² larger values indicate better
accuracy, and for bias proximity to zero indicates better average calibration. Prediction bias
is reported on both scales. B reduced cycle MAE and MAPE, while its larger cycle RMSE reflects
the influence of large errors. The paired intervals for both RMSE and MAE include zero on both
scales. The bias differences favor a downward shift in predictions with B in both bootstrap
designs. A's cycle bias was already negative, so that shift increased mean underprediction.

| n | metric | model_A | model_B | comparison |
| --- | --- | --- | --- | --- |
| 45 | cycle_rmse | 94.2827 | 98.3731 | 4.09038 |
| 45 | cycle_mae | 69.4414 | 68.4455 | -0.995986 |
| 45 | cycle_r2 | 0.663324 | 0.633478 | -0.0298465 |
| 45 | cycle_bias | -8.16279 | -24.4118 | -16.249 |
| 45 | log_rmse | 0.0519607 | 0.052154 | 0.000193289 |
| 45 | log_mae | 0.0396494 | 0.0385577 | -0.00109167 |
| 45 | log_r2 | 0.723313 | 0.721251 | -0.00206232 |
| 45 | log_bias | 0.00126122 | -0.00856281 | -0.00982403 |
| 45 | mape_pct | 9.11585 | 8.62273 | -0.493118 |
| 45 | relative_cycle_rmse_improvement |  |  | -0.0433842 |

31 evaluated cells had log variance outside the Batch 2 training min–max interval and
33 were outside at least one of Model B's two marginal intervals. These flags describe
marginal predictor range and cannot establish joint support. Every otherwise eligible cell
contributes to evaluation regardless of domain flag or error magnitude.

![Observed vs predicted and signed residuals](figures/phase4d_v2_external_predictions.png)

## Paired uncertainty

Each battery draw resamples cells with replacement inside each fixed policy, preserving policy
sizes and keeping observed lifetime and both predictions together. Each cluster draw resamples
nine whole policies with replacement, keeping all cells from each selected policy. Both analyses
use 10,000 draws and seed 20261207. The endpoints are the 2.5th and 97.5th percentiles of the
resampled differences. An interval spanning zero leaves both directions compatible with this
resampling analysis. Nine clusters provide limited information about policy-to-policy variation,
so the cluster interval is a sensitivity analysis with potentially unstable coverage.
These intervals condition on the frozen models and do not describe source fitting uncertainty.

| method | metric | estimate | ci95_low | ci95_high | draws | finite_draws | seed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| paired_battery_within_policy | cycle_rmse | 4.09038 | -8.28588 | 14.6732 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | cycle_mae | -0.995986 | -9.08908 | 6.76963 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | cycle_r2 | -0.0298465 | -0.110176 | 0.0596083 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | cycle_bias | -16.249 | -24.55 | -7.71503 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | log_rmse | 0.000193289 | -0.00662959 | 0.00634383 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | log_mae | -0.00109167 | -0.00599987 | 0.00356837 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | log_r2 | -0.00206232 | -0.070793 | 0.0699731 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | log_bias | -0.00982403 | -0.014929 | -0.00464364 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | mape_pct | -0.493118 | -1.59345 | 0.557082 | 10000 | 10000 | 20261207 |
| paired_battery_within_policy | relative_cycle_rmse_improvement | -0.0433842 | -0.15376 | 0.0954762 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | cycle_rmse | 4.09038 | -12.5728 | 19.4677 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | cycle_mae | -0.995986 | -13.3335 | 13.0841 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | cycle_r2 | -0.0298465 | -0.231872 | 0.0971178 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | cycle_bias | -16.249 | -29.8843 | -3.99866 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | log_rmse | 0.000193289 | -0.00841224 | 0.00919947 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | log_mae | -0.00109167 | -0.00838989 | 0.00697217 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | log_r2 | -0.00206232 | -0.198988 | 0.101806 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | log_bias | -0.00982403 | -0.0169454 | -0.0029994 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | mape_pct | -0.493118 | -2.08053 | 1.24271 | 10000 | 10000 | 20261207 |
| paired_policy_cluster | relative_cycle_rmse_improvement | -0.0433842 | -0.196214 | 0.144139 | 10000 | 10000 | 20261207 |

![Cell-level error differences and bootstrap intervals](figures/phase4d_v2_external_error_distribution.png)

## Policy and leave-one-policy-out sensitivity

Among the nine policies, B had lower cycle RMSE in 7
and higher cycle RMSE in 2. Each policy contains only a small
number of cells. In leave-one-policy-out (LOPO), frozen predictions were evaluated on the other
eight policies. B − A cycle RMSE ranged from -2.88 cycles
(omitting 6-5.6-4.4-3.834) to +7.03 cycles
(omitting 7-4.8-4.8-3.652). The overall RMSE ordering
changed under at least one omission.
Specifically, the ordering reversed when omitting either of the two policies where B had
higher cycle RMSE. Thus the pooled ordering is sensitive to policy composition even though
B had lower cycle RMSE within seven policies. The study compares predictive accuracy and
cannot establish causal policy effects.

![Per-policy cycle RMSE and MAE](figures/phase4d_v2_external_policy_rmse.png)

### Policy metrics

| metric | model_A | model_B | comparison | policy | n |
| --- | --- | --- | --- | --- | --- |
| cycle_rmse | 87.4053 | 63.6192 | -23.7861 | 3.6-6-5.6-4.755 | 5 |
| cycle_mae | 74.4561 | 42.4765 | -31.9796 | 3.6-6-5.6-4.755 | 5 |
| cycle_r2 | 0.104459 | 0.525554 | 0.421095 | 3.6-6-5.6-4.755 | 5 |
| cycle_bias | 25.0519 | 32.0857 | 7.03385 | 3.6-6-5.6-4.755 | 5 |
| log_rmse | 0.0536454 | 0.039863 | -0.0137824 | 3.6-6-5.6-4.755 | 5 |
| log_mae | 0.0443857 | 0.0259629 | -0.0184227 | 3.6-6-5.6-4.755 | 5 |
| log_r2 | -0.0148937 | 0.439604 | 0.454498 | 3.6-6-5.6-4.755 | 5 |
| log_bias | 0.015461 | 0.019898 | 0.00443701 | 3.6-6-5.6-4.755 | 5 |
| mape_pct | 10.6734 | 6.40915 | -4.26429 | 3.6-6-5.6-4.755 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.272135 | 3.6-6-5.6-4.755 | 5 |
| cycle_rmse | 99.8344 | 98.354 | -1.4804 | 4.4-5.6-5.2-4.252 | 5 |
| cycle_mae | 90.5998 | 75.5498 | -15.05 | 4.4-5.6-5.2-4.252 | 5 |
| cycle_r2 | 0.207249 | 0.230585 | 0.0233364 | 4.4-5.6-5.2-4.252 | 5 |
| cycle_bias | 0.638183 | -14.8993 | -15.5374 | 4.4-5.6-5.2-4.252 | 5 |
| log_rmse | 0.0519015 | 0.0496272 | -0.00227427 | 4.4-5.6-5.2-4.252 | 5 |
| log_mae | 0.0471131 | 0.0389477 | -0.00816539 | 4.4-5.6-5.2-4.252 | 5 |
| log_r2 | 0.234617 | 0.300224 | 0.065607 | 4.4-5.6-5.2-4.252 | 5 |
| log_bias | 0.00367521 | -0.00522992 | -0.00890513 | 4.4-5.6-5.2-4.252 | 5 |
| mape_pct | 10.8838 | 8.66716 | -2.21668 | 4.4-5.6-5.2-4.252 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.0148286 | 4.4-5.6-5.2-4.252 | 5 |
| cycle_rmse | 115.182 | 146.433 | 31.2506 | 4.8-5.2-5.2-4.16 | 5 |
| cycle_mae | 74.001 | 96.6834 | 22.6825 | 4.8-5.2-5.2-4.16 | 5 |
| cycle_r2 | -0.266555 | -1.04706 | -0.780504 | 4.8-5.2-5.2-4.16 | 5 |
| cycle_bias | -41.8129 | -96.6834 | -54.8705 | 4.8-5.2-5.2-4.16 | 5 |
| log_rmse | 0.0528657 | 0.0700343 | 0.0171686 | 4.8-5.2-5.2-4.16 | 5 |
| log_mae | 0.0349087 | 0.0476469 | 0.0127382 | 4.8-5.2-5.2-4.16 | 5 |
| log_r2 | -0.231771 | -1.16174 | -0.929971 | 4.8-5.2-5.2-4.16 | 5 |
| log_bias | -0.0187177 | -0.0476469 | -0.0289292 | 4.8-5.2-5.2-4.16 | 5 |
| mape_pct | 7.46429 | 9.79911 | 2.33482 | 4.8-5.2-5.2-4.16 | 5 |
| relative_cycle_rmse_improvement |  |  | -0.271315 | 4.8-5.2-5.2-4.16 | 5 |
| cycle_rmse | 107.061 | 102.465 | -4.59613 | 5.2-5.2-4.8-4.16 | 5 |
| cycle_mae | 78.0072 | 73.8705 | -4.13667 | 5.2-5.2-4.8-4.16 | 5 |
| cycle_r2 | -0.314546 | -0.204102 | 0.110444 | 5.2-5.2-4.8-4.16 | 5 |
| cycle_bias | -58.3105 | -47.5563 | 10.7542 | 5.2-5.2-4.8-4.16 | 5 |
| log_rmse | 0.0504907 | 0.0475154 | -0.00297528 | 5.2-5.2-4.8-4.16 | 5 |
| log_mae | 0.0375963 | 0.0351835 | -0.00241279 | 5.2-5.2-4.8-4.16 | 5 |
| log_r2 | -0.299481 | -0.150843 | 0.148637 | 5.2-5.2-4.8-4.16 | 5 |
| log_bias | -0.0282618 | -0.0228221 | 0.00543965 | 5.2-5.2-4.8-4.16 | 5 |
| mape_pct | 8.07936 | 7.64127 | -0.438086 | 5.2-5.2-4.8-4.16 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.0429299 | 5.2-5.2-4.8-4.16 | 5 |
| cycle_rmse | 110.934 | 153.526 | 42.5923 | 6-5.6-4.4-3.834 | 5 |
| cycle_mae | 79.7921 | 122.211 | 42.4188 | 6-5.6-4.4-3.834 | 5 |
| cycle_r2 | -0.302656 | -1.49498 | -1.19232 | 6-5.6-4.4-3.834 | 5 |
| cycle_bias | -79.7454 | -122.211 | -42.4655 | 6-5.6-4.4-3.834 | 5 |
| log_rmse | 0.0529628 | 0.0767481 | 0.0237853 | 6-5.6-4.4-3.834 | 5 |
| log_mae | 0.0389449 | 0.0624995 | 0.0235546 | 6-5.6-4.4-3.834 | 5 |
| log_r2 | -0.280123 | -1.6881 | -1.40798 | 6-5.6-4.4-3.834 | 5 |
| log_bias | -0.0389186 | -0.0624995 | -0.0235809 | 6-5.6-4.4-3.834 | 5 |
| mape_pct | 8.26972 | 12.9522 | 4.68246 | 6-5.6-4.4-3.834 | 5 |
| relative_cycle_rmse_improvement |  |  | -0.383944 | 6-5.6-4.4-3.834 | 5 |
| cycle_rmse | 114.421 | 97.4452 | -16.9762 | 7-4.8-4.8-3.652 | 5 |
| cycle_mae | 72.5955 | 71.7258 | -0.869711 | 7-4.8-4.8-3.652 | 5 |
| cycle_r2 | -1.07756 | -0.506812 | 0.570744 | 7-4.8-4.8-3.652 | 5 |
| cycle_bias | -59.1118 | -66.6193 | -7.50754 | 7-4.8-4.8-3.652 | 5 |
| log_rmse | 0.0573514 | 0.0486387 | -0.00871264 | 7-4.8-4.8-3.652 | 5 |
| log_mae | 0.0365184 | 0.0366909 | 0.00017253 | 7-4.8-4.8-3.652 | 5 |
| log_r2 | -1.08891 | -0.502438 | 0.586472 | 7-4.8-4.8-3.652 | 5 |
| log_bias | -0.0294768 | -0.034033 | -0.0045562 | 7-4.8-4.8-3.652 | 5 |
| mape_pct | 7.63094 | 7.86059 | 0.229646 | 7-4.8-4.8-3.652 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.148366 | 7-4.8-4.8-3.652 | 5 |
| cycle_rmse | 49.492 | 40.5478 | -8.94419 | 8-4.4-4.4-3.94 | 5 |
| cycle_mae | 35.1885 | 35.1748 | -0.0137882 | 8-4.4-4.4-3.94 | 5 |
| cycle_r2 | 0.265804 | 0.507193 | 0.241389 | 8-4.4-4.4-3.94 | 5 |
| cycle_bias | 29.2925 | 14.2737 | -15.0188 | 8-4.4-4.4-3.94 | 5 |
| log_rmse | 0.0304636 | 0.0252074 | -0.00525627 | 8-4.4-4.4-3.94 | 5 |
| log_mae | 0.0218427 | 0.0219758 | 0.000133075 | 8-4.4-4.4-3.94 | 5 |
| log_r2 | 0.302357 | 0.522334 | 0.219976 | 8-4.4-4.4-3.94 | 5 |
| log_bias | 0.0185062 | 0.00923678 | -0.0092694 | 8-4.4-4.4-3.94 | 5 |
| mape_pct | 5.27969 | 5.12502 | -0.154674 | 8-4.4-4.4-3.94 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.18072 | 8-4.4-4.4-3.94 | 5 |
| cycle_rmse | 71.589 | 59.2433 | -12.3457 | 8-6-4.8-3 | 5 |
| cycle_mae | 63.5723 | 53.6481 | -9.92422 | 8-6-4.8-3 | 5 |
| cycle_r2 | -0.0925601 | 0.251776 | 0.344336 | 8-6-4.8-3 | 5 |
| cycle_bias | 53.7726 | 40.929 | -12.8436 | 8-6-4.8-3 | 5 |
| log_rmse | 0.054161 | 0.0455185 | -0.00864249 | 8-6-4.8-3 | 5 |
| log_mae | 0.0471574 | 0.0402812 | -0.00687624 | 8-6-4.8-3 | 5 |
| log_r2 | -0.143346 | 0.19243 | 0.335775 | 8-6-4.8-3 | 5 |
| log_bias | 0.0407058 | 0.0318603 | -0.00884544 | 8-6-4.8-3 | 5 |
| mape_pct | 11.6525 | 9.80259 | -1.8499 | 8-6-4.8-3 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.172452 | 8-6-4.8-3 | 5 |
| cycle_rmse | 68.5162 | 56.6847 | -11.8315 | 8-7-5.2-2.68 | 5 |
| cycle_mae | 56.7604 | 44.6693 | -12.0911 | 8-7-5.2-2.68 | 5 |
| cycle_r2 | -0.480906 | -0.0136128 | 0.467294 | 8-7-5.2-2.68 | 5 |
| cycle_bias | 56.7604 | 40.9746 | -15.7858 | 8-7-5.2-2.68 | 5 |
| log_rmse | 0.0585481 | 0.0479852 | -0.0105628 | 8-7-5.2-2.68 | 5 |
| log_mae | 0.0483776 | 0.0378313 | -0.0105463 | 8-7-5.2-2.68 | 5 |
| log_r2 | -0.551374 | -0.0420933 | 0.509281 | 8-7-5.2-2.68 | 5 |
| log_bias | 0.0483776 | 0.034171 | -0.0142067 | 8-7-5.2-2.68 | 5 |
| mape_pct | 12.1088 | 9.34749 | -2.76136 | 8-7-5.2-2.68 | 5 |
| relative_cycle_rmse_improvement |  |  | 0.172682 | 8-7-5.2-2.68 | 5 |

### LOPO metrics

| metric | model_A | model_B | comparison | omitted_policy | n |
| --- | --- | --- | --- | --- | --- |
| cycle_rmse | 95.1074 | 101.887 | 6.77975 | 3.6-6-5.6-4.755 | 40 |
| cycle_mae | 68.8146 | 71.6916 | 2.87696 | 3.6-6-5.6-4.755 | 40 |
| cycle_r2 | 0.683893 | 0.63722 | -0.0466738 | 3.6-6-5.6-4.755 | 40 |
| cycle_bias | -12.3146 | -31.474 | -19.1594 | 3.6-6-5.6-4.755 | 40 |
| log_rmse | 0.0517463 | 0.0534922 | 0.00174591 | 3.6-6-5.6-4.755 | 40 |
| log_mae | 0.0390574 | 0.0401321 | 0.00107471 | 3.6-6-5.6-4.755 | 40 |
| log_r2 | 0.747944 | 0.730648 | -0.0172956 | 3.6-6-5.6-4.755 | 40 |
| log_bias | -0.000513757 | -0.0121204 | -0.0116067 | 3.6-6-5.6-4.755 | 40 |
| mape_pct | 8.92115 | 8.89943 | -0.0217217 | 3.6-6-5.6-4.755 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.0712852 | 3.6-6-5.6-4.755 | 40 |
| cycle_rmse | 93.5656 | 98.3754 | 4.80988 | 4.4-5.6-5.2-4.252 | 40 |
| cycle_mae | 66.7966 | 67.5574 | 0.760767 | 4.4-5.6-5.2-4.252 | 40 |
| cycle_r2 | 0.680206 | 0.646482 | -0.0337241 | 4.4-5.6-5.2-4.252 | 40 |
| cycle_bias | -9.26291 | -25.6009 | -16.338 | 4.4-5.6-5.2-4.252 | 40 |
| log_rmse | 0.0519681 | 0.0524613 | 0.000493182 | 4.4-5.6-5.2-4.252 | 40 |
| log_mae | 0.0387165 | 0.038509 | -0.000207458 | 4.4-5.6-5.2-4.252 | 40 |
| log_r2 | 0.736166 | 0.731135 | -0.00503137 | 4.4-5.6-5.2-4.252 | 40 |
| log_bias | 0.000959469 | -0.00897942 | -0.00993889 | 4.4-5.6-5.2-4.252 | 40 |
| mape_pct | 8.89485 | 8.61718 | -0.277673 | 4.4-5.6-5.2-4.252 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.0514065 | 4.4-5.6-5.2-4.252 | 40 |
| cycle_rmse | 91.3346 | 90.5903 | -0.744344 | 4.8-5.2-5.2-4.16 | 40 |
| cycle_mae | 68.8715 | 64.9157 | -3.95579 | 4.8-5.2-5.2-4.16 | 40 |
| cycle_r2 | 0.682602 | 0.687755 | 0.00515227 | 4.8-5.2-5.2-4.16 | 40 |
| cycle_bias | -3.95653 | -15.3778 | -11.4213 | 4.8-5.2-5.2-4.16 | 40 |
| log_rmse | 0.0518465 | 0.0494666 | -0.00237988 | 4.8-5.2-5.2-4.16 | 40 |
| log_mae | 0.040242 | 0.0374216 | -0.00282041 | 4.8-5.2-5.2-4.16 | 40 |
| log_r2 | 0.730092 | 0.754302 | 0.0242102 | 4.8-5.2-5.2-4.16 | 40 |
| log_bias | 0.00375858 | -0.0036773 | -0.00743588 | 4.8-5.2-5.2-4.16 | 40 |
| mape_pct | 9.32229 | 8.47568 | -0.84661 | 4.8-5.2-5.2-4.16 | 40 |
| relative_cycle_rmse_improvement |  |  | 0.00814964 | 4.8-5.2-5.2-4.16 | 40 |
| cycle_rmse | 92.5614 | 97.8495 | 5.28812 | 5.2-5.2-4.8-4.16 | 40 |
| cycle_mae | 68.3707 | 67.7673 | -0.603401 | 5.2-5.2-4.8-4.16 | 40 |
| cycle_r2 | 0.676885 | 0.638911 | -0.0379743 | 5.2-5.2-4.8-4.16 | 40 |
| cycle_bias | -1.89432 | -21.5187 | -19.6244 | 5.2-5.2-4.8-4.16 | 40 |
| log_rmse | 0.0521416 | 0.0527051 | 0.000563577 | 5.2-5.2-4.8-4.16 | 40 |
| log_mae | 0.0399061 | 0.0389795 | -0.000926533 | 5.2-5.2-4.8-4.16 | 40 |
| log_r2 | 0.727949 | 0.722037 | -0.00591275 | 5.2-5.2-4.8-4.16 | 40 |
| log_bias | 0.00495159 | -0.0067804 | -0.011732 | 5.2-5.2-4.8-4.16 | 40 |
| mape_pct | 9.24541 | 8.74541 | -0.499997 | 5.2-5.2-4.8-4.16 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.0571309 | 5.2-5.2-4.8-4.16 | 40 |
| cycle_rmse | 91.9897 | 89.1103 | -2.87936 | 6-5.6-4.4-3.834 | 40 |
| cycle_mae | 68.1476 | 61.7248 | -6.42283 | 6-5.6-4.4-3.834 | 40 |
| cycle_r2 | 0.68341 | 0.702919 | 0.0195089 | 6-5.6-4.4-3.834 | 40 |
| cycle_bias | 0.785036 | -12.1869 | -12.9719 | 6-5.6-4.4-3.834 | 40 |
| log_rmse | 0.0518341 | 0.0482054 | -0.00362869 | 6-5.6-4.4-3.834 | 40 |
| log_mae | 0.0397375 | 0.035565 | -0.00417246 | 6-5.6-4.4-3.834 | 40 |
| log_r2 | 0.732899 | 0.768987 | 0.0360882 | 6-5.6-4.4-3.834 | 40 |
| log_bias | 0.0062837 | -0.00182072 | -0.00810442 | 6-5.6-4.4-3.834 | 40 |
| mape_pct | 9.22161 | 8.08155 | -1.14006 | 6-5.6-4.4-3.834 | 40 |
| relative_cycle_rmse_improvement |  |  | 0.0313009 | 6-5.6-4.4-3.834 | 40 |
| cycle_rmse | 91.4541 | 98.4884 | 7.03437 | 7-4.8-4.8-3.652 | 40 |
| cycle_mae | 69.0472 | 68.0354 | -1.01177 | 7-4.8-4.8-3.652 | 40 |
| cycle_r2 | 0.695228 | 0.64654 | -0.0486874 | 7-4.8-4.8-3.652 | 40 |
| cycle_bias | -1.79417 | -19.1359 | -17.3417 | 7-4.8-4.8-3.652 | 40 |
| log_rmse | 0.051247 | 0.0525769 | 0.00132986 | 7-4.8-4.8-3.652 | 40 |
| log_mae | 0.0400408 | 0.0387911 | -0.0012497 | 7-4.8-4.8-3.652 | 40 |
| log_r2 | 0.743005 | 0.729494 | -0.0135111 | 7-4.8-4.8-3.652 | 40 |
| log_bias | 0.00510347 | -0.00537904 | -0.0104825 | 7-4.8-4.8-3.652 | 40 |
| mape_pct | 9.30146 | 8.718 | -0.583463 | 7-4.8-4.8-3.652 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.076917 | 7-4.8-4.8-3.652 | 40 |
| cycle_rmse | 98.4591 | 103.351 | 4.89176 | 8-4.4-4.4-3.94 | 40 |
| cycle_mae | 73.7231 | 72.6043 | -1.11876 | 8-4.4-4.4-3.94 | 40 |
| cycle_r2 | 0.661942 | 0.627516 | -0.034426 | 8-4.4-4.4-3.94 | 40 |
| cycle_bias | -12.8447 | -29.2475 | -16.4028 | 8-4.4-4.4-3.94 | 40 |
| log_rmse | 0.05405 | 0.0545951 | 0.000545054 | 8-4.4-4.4-3.94 | 40 |
| log_mae | 0.0418753 | 0.0406305 | -0.00124477 | 8-4.4-4.4-3.94 | 40 |
| log_r2 | 0.726626 | 0.721084 | -0.00554135 | 8-4.4-4.4-3.94 | 40 |
| log_bias | -0.000894403 | -0.0107878 | -0.00989336 | 8-4.4-4.4-3.94 | 40 |
| mape_pct | 9.59537 | 9.05994 | -0.535423 | 8-4.4-4.4-3.94 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.0496831 | 8-4.4-4.4-3.94 | 40 |
| cycle_rmse | 96.7458 | 102.216 | 5.47059 | 8-6-4.8-3 | 40 |
| cycle_mae | 70.1751 | 70.2951 | 0.120043 | 8-6-4.8-3 | 40 |
| cycle_r2 | 0.616144 | 0.571505 | -0.0446384 | 8-6-4.8-3 | 40 |
| cycle_bias | -15.9047 | -32.5794 | -16.6747 | 8-6-4.8-3 | 40 |
| log_rmse | 0.0516791 | 0.052925 | 0.00124588 | 8-6-4.8-3 | 40 |
| log_mae | 0.0387109 | 0.0383423 | -0.000368602 | 8-6-4.8-3 | 40 |
| log_r2 | 0.70079 | 0.686189 | -0.0146007 | 8-6-4.8-3 | 40 |
| log_bias | -0.00366935 | -0.0136157 | -0.00994635 | 8-6-4.8-3 | 40 |
| mape_pct | 8.79877 | 8.47525 | -0.323519 | 8-6-4.8-3 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.056546 | 8-6-4.8-3 | 40 |
| cycle_rmse | 97.0235 | 102.398 | 5.37407 | 8-7-5.2-2.68 | 40 |
| cycle_mae | 71.0266 | 71.4175 | 0.390908 | 8-7-5.2-2.68 | 40 |
| cycle_r2 | 0.503079 | 0.446506 | -0.0565728 | 8-7-5.2-2.68 | 40 |
| cycle_bias | -16.2782 | -32.5851 | -16.3069 | 8-7-5.2-2.68 | 40 |
| log_rmse | 0.0510776 | 0.0526519 | 0.0015743 | 8-7-5.2-2.68 | 40 |
| log_mae | 0.0385584 | 0.0386485 | 9.01599e-05 | 8-7-5.2-2.68 | 40 |
| log_r2 | 0.569972 | 0.543055 | -0.0269169 | 8-7-5.2-2.68 | 40 |
| log_bias | -0.00462833 | -0.0139045 | -0.0092762 | 8-7-5.2-2.68 | 40 |
| mape_pct | 8.74172 | 8.53213 | -0.209588 | 8-7-5.2-2.68 | 40 |
| relative_cycle_rmse_improvement |  |  | -0.0553894 | 8-7-5.2-2.68 | 40 |

## Cell-level predictions and domain flags

| mat_row | barcode | policy | first_crossing_cycle | predicted_cycles_A | predicted_cycles_B | cycle_error_A | cycle_error_B | abs_cycle_error_B_minus_A | log_variance_domain | mean_energy_efficiency_domain | model_A_domain | model_B_domain |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | EL150800769633 | 4.8-5.2-5.2-4.16 | 857 | 920.301 | 823.49 | 63.301 | -33.5099 | -29.7911 | below | within range | extrapolation | extrapolation |
| 1 | EL150800770294 | 3.6-6-5.6-4.755 | 761 | 785.319 | 755.824 | 24.3192 | -5.1765 | -19.1427 | below | above | extrapolation | extrapolation |
| 2 | EL150800768005 | 3.6-6-5.6-4.755 | 743 | 653.679 | 723.297 | -89.3209 | -19.7031 | -69.6178 | within range | above | within range | extrapolation |
| 3 | EL150800767995 | 8-4.4-4.4-3.94 | 778 | 764.964 | 779.658 | -13.0363 | 1.65845 | -11.3778 | below | above | extrapolation | extrapolation |
| 4 | EL150800767970 | 8-6-4.8-3 | 657 | 685.986 | 676.296 | 28.9856 | 19.2955 | -9.69003 | within range | within range | within range | within range |
| 5 | EL150800767943 | 4.4-5.6-5.2-4.252 | 914 | 845.511 | 883.283 | -68.4886 | -30.717 | -37.7716 | below | above | extrapolation | extrapolation |
| 6 | EL150800767941 | 8-4.4-4.4-3.94 | 707 | 724.031 | 738.928 | 17.0309 | 31.9278 | 14.897 | within range | above | within range | extrapolation |
| 7 | EL150800767959 | 8-6-4.8-3 | 530 | 597.794 | 603.014 | 67.7944 | 73.0144 | 5.22002 | within range | within range | within range | within range |
| 8 | EL150800767930 | 4.4-5.6-5.2-4.252 | 678 | 801.059 | 753.013 | 123.059 | 75.013 | -48.0464 | below | within range | extrapolation | extrapolation |
| 9 | EL150800716817 | 8-7-5.2-2.68 | 443 | 491.963 | 433.763 | 48.9627 | -9.23658 | -39.7261 | within range | within range | within range | within range |
| 10 | EL150800769570 | 4.8-5.2-5.2-4.16 | 873 | 848.522 | 824.666 | -24.478 | -48.3342 | 23.8562 | below | above | extrapolation | extrapolation |
| 11 | EL150800769461 | 4.8-5.2-5.2-4.16 | 864 | 846.158 | 811.26 | -17.8417 | -52.74 | 34.8983 | below | above | extrapolation | extrapolation |
| 12 | EL150800769428 | 6-5.6-4.4-3.834 | 819 | 804.413 | 787.975 | -14.5873 | -31.0255 | 16.4382 | below | above | extrapolation | extrapolation |
| 13 | EL150800769455 | 6-5.6-4.4-3.834 | 772 | 772.117 | 745.607 | 0.116834 | -26.3929 | 26.276 | below | above | extrapolation | extrapolation |
| 14 | EL150800769457 | 8-4.4-4.4-3.94 | 608 | 653.707 | 638.613 | 45.7075 | 30.6126 | -15.0948 | within range | within range | within range | within range |
| 15 | EL150800769471 | 8-4.4-4.4-3.94 | 676 | 774.464 | 735.422 | 98.4642 | 59.4222 | -39.042 | below | within range | extrapolation | extrapolation |
| 16 | EL150800769429 | 7-4.8-4.8-3.652 | 910 | 824.679 | 816.482 | -85.321 | -93.5177 | 8.19665 | below | above | extrapolation | extrapolation |
| 17 | EL150800769470 | 7-4.8-4.8-3.652 | 828 | 857.718 | 840.766 | 29.7178 | 12.7662 | -16.9516 | below | above | extrapolation | extrapolation |
| 18 | EL150800768021 | 3.6-6-5.6-4.755 | 907 | 872.81 | 905.903 | -34.1897 | -1.09737 | -33.0923 | below | above | extrapolation | extrapolation |
| 19 | EL150800768014 | 7-4.8-4.8-3.652 | 992 | 752.708 | 806.059 | -239.292 | -185.941 | -53.351 | below | above | extrapolation | extrapolation |
| 20 | EL150800767925 | 3.6-6-5.6-4.755 | 748 | 819.786 | 806.222 | 71.7857 | 58.2223 | -13.5634 | below | above | extrapolation | extrapolation |
| 21 | EL150800767228 | 4.8-5.2-5.2-4.16 | 774 | 791.169 | 741.234 | 17.1692 | -32.7658 | 15.5966 | below | within range | extrapolation | extrapolation |
| 22 | EL150800767181 | 8-6-4.8-3 | 672 | 647.501 | 640.202 | -24.4993 | -31.7977 | 7.29839 | within range | within range | within range | within range |
| 23 | EL150800768023 | 6-5.6-4.4-3.834 | 1039 | 825.422 | 770.291 | -213.578 | -268.709 | 55.1313 | below | within range | extrapolation | extrapolation |
| 24 | EL150800767958 | 4.4-5.6-5.2-4.252 | 989 | 832.584 | 793.594 | -156.416 | -195.406 | 38.9901 | below | above | extrapolation | extrapolation |
| 25 | EL150800768020 | 8-7-5.2-2.68 | 454 | 571.322 | 524.433 | 117.322 | 70.4326 | -46.8892 | within range | within range | within range | within range |
| 26 | EL150800767979 | 8-7-5.2-2.68 | 477 | 558.655 | 576.741 | 81.655 | 99.7405 | 18.0855 | within range | within range | within range | within range |
| 27 | EL150800719444 | 8-6-4.8-3 | 501 | 610.828 | 588.02 | 109.828 | 87.0198 | -22.8077 | within range | within range | within range | within range |
| 28 | EL150800719247 | 6-5.6-4.4-3.834 | 829 | 767.508 | 727.74 | -61.4923 | -101.26 | 39.7681 | below | within range | extrapolation | extrapolation |
| 29 | EL150800769645 | 5.2-5.2-4.8-4.16 | 888 | 785.493 | 843.653 | -102.507 | -44.3469 | -58.1601 | below | above | extrapolation | extrapolation |
| 30 | EL150800769644 | 3.6-6-5.6-4.755 | 616 | 768.665 | 744.183 | 152.665 | 128.183 | -24.4818 | below | above | extrapolation | extrapolation |
| 31 | EL150800769574 | 8-6-4.8-3 | 560 | 646.755 | 617.113 | 86.7546 | 57.1129 | -29.6417 | within range | within range | within range | within range |
| 32 | EL150800769396 | 7-4.8-4.8-3.652 | 755 | 758.992 | 691.879 | 3.99158 | -63.1215 | 59.1299 | below | within range | extrapolation | extrapolation |
| 33 | EL150800769460 | 8-7-5.2-2.68 | 506 | 523.904 | 535.259 | 17.9041 | 29.2591 | 11.355 | within range | within range | within range | within range |
| 34 | EL150800769604 | 5.2-5.2-4.8-4.16 | 892 | 941.242 | 957.786 | 49.2416 | 65.7855 | 16.5439 | below | above | extrapolation | extrapolation |
| 35 | EL150800769458 | 4.8-5.2-5.2-4.16 | 1082 | 834.785 | 765.933 | -247.215 | -316.067 | 68.8522 | below | within range | extrapolation | extrapolation |
| 36 | EL150800769427 | 8-7-5.2-2.68 | 600 | 617.958 | 614.678 | 17.9585 | 14.6776 | -3.28087 | within range | within range | within range | within range |
| 37 | EL150800769468 | 7-4.8-4.8-3.652 | 864 | 859.345 | 860.718 | -4.65478 | -3.28228 | -1.3725 | below | above | extrapolation | extrapolation |
| 38 | EL150800769426 | 5.2-5.2-4.8-4.16 | 1056 | 846.78 | 844.444 | -209.22 | -211.556 | 2.33603 | below | above | extrapolation | extrapolation |
| 39 | EL150800767945 | 8-4.4-4.4-3.94 | 739 | 737.296 | 686.747 | -1.70392 | -52.2527 | 50.5487 | within range | within range | within range | within range |
| 40 | EL150800769414 | 4.4-5.6-5.2-4.252 | 872 | 927.532 | 928.731 | 55.5325 | 56.7307 | 1.1982 | below | above | extrapolation | extrapolation |
| 41 | EL150800767197 | 5.2-5.2-4.8-4.16 | 837 | 812.907 | 800.732 | -24.0931 | -36.2685 | 12.1754 | below | above | extrapolation | extrapolation |
| 42 | EL150800767966 | 5.2-5.2-4.8-4.16 | 775 | 770.026 | 763.604 | -4.97449 | -11.3959 | 6.42144 | below | above | extrapolation | extrapolation |
| 43 | EL150800767956 | 4.4-5.6-5.2-4.252 | 751 | 800.503 | 770.883 | 49.5031 | 19.8827 | -29.6204 | below | above | extrapolation | extrapolation |
| 44 | EL150800767976 | 6-5.6-4.4-3.834 | 943 | 833.813 | 759.333 | -109.187 | -183.667 | 74.4803 | below | within range | extrapolation | extrapolation |

The companion CSVs preserve full numeric precision, including each frozen log prediction,
domain bounds and endpoint audit evidence.
