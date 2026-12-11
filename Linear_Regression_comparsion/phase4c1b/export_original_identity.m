here = fileparts(mfilename('fullpath'));
raw = fullfile(here, 'original_data', '2017-05-12_batchdata_updated_struct_errorcorrect.mat');
m = matfile(raw, 'Writable', false);
n = size(m,'batch',2);
mat_row = (0:n-1)'; channel = strings(n,1); barcode = strings(n,1); policy = strings(n,1);
for k = 1:n
    x = m.batch(1,k);
    channel(k) = string(x.channel_id);
    barcode(k) = string(x.barcode);
    policy(k) = string(x.policy_readable);
    clear x
end
writetable(table(mat_row,channel,barcode,policy),fullfile(here,'original_mat_identity.csv'));
disp(['Exported ',num2str(n),' original identities']);
