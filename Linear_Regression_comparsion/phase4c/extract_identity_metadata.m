% Metadata-only export from the original MATLAB v7.3 struct.
% MATLAB matfile returns a selected struct element. This script references
% ONLY channel_id, barcode and policy_readable; it never references or writes
% cycle_life, summary trajectories, or model predictions.
here = fileparts(mfilename('fullpath'));
raw = fullfile(here, '..', 'phase4b', 'external_data', ...
    '2019-01-24_batchdata_updated_struct_errorcorrect.mat');
m = matfile(raw, 'Writable', false);
dimensions = size(m, 'batch');
assert(isequal(dimensions, [1 45]));
mat_row = (0:44)';
channel = strings(45, 1);
barcode = strings(45, 1);
policy = strings(45, 1);
for k = 1:45
    element = m.batch(1, k);
    channel(k) = string(element.channel_id);
    barcode(k) = string(element.barcode);
    policy(k) = string(element.policy_readable);
    clear element
end
metadata = table(mat_row, channel, barcode, policy);
writetable(metadata, fullfile(here, 'mat_identity_metadata.csv'));
disp(['Exported ', num2str(height(metadata)), ' metadata rows.']);
