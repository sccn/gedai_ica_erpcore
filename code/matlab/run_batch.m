function run_batch(step, iProcess, nProcesses)
% RUN_BATCH - one of several MATLAB processes that share the 240 recordings of a step.
% Started by code/run_batch.sh. A recording whose output exists is skipped, so a batch
% that was interrupted is simply started again. A recording that fails is recorded with
% its error message and the batch goes on.
%
% Usage (on the compute server):
%   >> run_batch('controlled', 1, 3);  % process 1 of 3
%
% Inputs:
%   step       - 'controlled' (run_recording: common stream and both arms),
%                'native' (run_native_gedai), 'nativeica' (run_native_ica: ICA and
%                ICLabel without rejection, post hoc, after 'native'), 'loss' (loss_diagnostic),
%                'lossnoref' (loss_diagnostic without the first average reference) or
%                'leakage' (run_leakage: the 40 N170 recordings only)
%   iProcess   - number of this process, 1 to nProcesses
%   nProcesses - number of processes that share the recordings
%
% Recording k (tasks in the outer loop, participants in the inner one) goes to the
% process for which mod(k - 1, nProcesses) + 1 equals iProcess.

cfg      = study_setup();
tasks    = { 'flankers' 'MMN' 'N170' 'N2pc' 'N400' 'P3' };
subjects = arrayfun(@(x) sprintf('sub-%03d', x), 1:40, 'UniformOutput', false);
[iSubject, iTask] = ndgrid(1:numel(subjects), 1:numel(tasks));
list = [ subjects(iSubject(:))' tasks(iTask(:))' ];
if strcmp(step, 'leakage'), list = list(strcmp(list(:, 2), 'N170'), :); end
list = list(iProcess:nProcesses:end, :);

% the file each step writes last: when it exists the recording is done
switch step
    case 'controlled', usesPool = true;  marker = @(subject, task) fullfile(cfg.derivatives, subject, sprintf('%s_task-%s_qc.json', subject, task));
    case 'native',     usesPool = true;  marker = @(subject, task) fullfile(cfg.derivatives_native, subject, sprintf('%s_task-%s_desc-nativegedai_qc.json', subject, task));
    case 'nativeica',  usesPool = false; marker = @(subject, task) fullfile(cfg.derivatives_native, subject, sprintf('%s_task-%s_desc-nativeica_qc.json', subject, task));
    case 'loss',       usesPool = false; marker = @(subject, task) fullfile(cfg.derivatives_native, 'diagnostic', sprintf('%s_task-%s_loss.json', subject, task));
    case 'lossnoref',  usesPool = false; marker = @(subject, task) fullfile(cfg.derivatives_native, 'diagnostic', sprintf('%s_task-%s_loss_noreference.json', subject, task));
    case 'leakage',    usesPool = true;  marker = @(subject, task) fullfile(cfg.derivatives, 'leakage', subject, sprintf('%s_task-%s_leakage_qc.json', subject, task));
    otherwise, error('run_batch:step', 'Unknown step %s', step);
end
faildir = fullfile(cfg.logs, 'failed');
suffix  = ''; % the failure files of a variant carry its name
if ~strcmp(cfg.variant, 'written'), suffix = [ '_' cfg.variant ]; end
if ~exist(faildir, 'dir'), mkdir(faildir); end

% one pool per process, with its own job folder: several MATLAB processes that start a
% pool at the same moment otherwise write in the same folder
if usesPool
    cluster = parcluster('Processes');
    storage = fullfile(cfg.root, 'temp', sprintf('pool_%s_%s_%dof%d', step, cfg.variant, iProcess, nProcesses));
    if ~exist(storage, 'dir'), mkdir(storage); end
    cluster.JobStorageLocation = storage;
    parpool(cluster, cfg.nthreads);
end

nDone = 0; nSkipped = 0; nFailed = 0;
for iRec = 1:size(list, 1)
    subject  = list{iRec, 1};
    task     = list{iRec, 2};
    base     = sprintf('%s_task-%s', subject, task);
    failfile = fullfile(faildir, sprintf('%s_%s%s.txt', base, step, suffix));
    if exist(marker(subject, task), 'file')
        nSkipped = nSkipped + 1;
        continue
    end
    try
        switch step
            case 'controlled', run_recording(subject, task, 'full', cfg);
            case 'native',     run_native_gedai(subject, task, cfg);
            case 'nativeica',  run_native_ica(subject, task, cfg);
            case 'loss',       loss_diagnostic(subject, task, cfg);
            case 'lossnoref',  loss_diagnostic(subject, task, cfg, false);
            case 'leakage',    run_leakage(subject, cfg);
        end
        nDone = nDone + 1;
        if exist(failfile, 'file'), delete(failfile); end
    catch err
        nFailed = nFailed + 1;
        fid = fopen(failfile, 'w');
        fprintf(fid, '%s\n', getReport(err, 'extended', 'hyperlinks', 'off'));
        fclose(fid);
        fprintf('RUN_BATCH_FAILED %s %s: %s\n', step, base, err.message);
    end
end
fprintf('RUN_BATCH_DONE %s (%s) process %d of %d: %d done, %d skipped, %d failed\n', step, cfg.variant, iProcess, nProcesses, nDone, nSkipped, nFailed);
