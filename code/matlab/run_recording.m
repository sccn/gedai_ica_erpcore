function qc = run_recording(subject, task, mode, cfg)
% RUN_RECORDING - one recording through the common stream and both cleaning arms of the
% controlled comparison (docs/parameters.md sections 4 to 7), with its quality numbers.
%
% Usage (on the compute server, through code/run_matlab.sh):
%   >> run_recording('sub-001', 'P3');           % full run
%   >> run_recording('sub-001', 'P3', 'pilot');  % adds the repeat checks of the pilot
%
% Inputs:
%   subject - 'sub-001' to 'sub-040'
%   task    - 'flankers', 'MMN', 'N170', 'N2pc', 'N400' or 'P3'
%   mode    - 'full' (default) or 'pilot'
%   cfg     - optional, output of study_setup (run_batch.m calls it once for all)
%
% Files written in <root>/derivatives/<subject>/, all continuous, 256 Hz:
%   <subject>_task-<task>_desc-branch_eeg.set  input of both arms (kept channels)
%   <subject>_task-<task>_desc-common_eeg.set  same, 30 channels, average reference
%   <subject>_task-<task>_desc-ica_eeg.set     arm A, 30 channels, average reference
%   <subject>_task-<task>_desc-gedai_eeg.set   arm B, 30 channels, average reference
%   <subject>_task-<task>_desc-eog_eeg.set     two bipolar EOG channels, same samples
%   <subject>_task-<task>_qc.json              the quality numbers of the recording
% The pilot also writes the quality numbers in the repository, results/qc/pilot/.

if nargin < 3 || isempty(mode), mode = 'full'; end
if nargin < 4, cfg = study_setup(); end
repo   = fileparts(fileparts(fileparts(which('study_setup'))));
base   = sprintf('%s_task-%s', subject, task);
outdir = fullfile(cfg.derivatives, subject);
if ~exist(outdir, 'dir'), mkdir(outdir); end
if ~exist(cfg.logs, 'dir'), mkdir(cfg.logs); end
tAll = tic;

qc.subject = subject;
qc.task    = task;
qc.mode    = mode;
qc.variant = cfg.variant;
qc.started = char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z'''));
qc.matlab  = version;
qc.threads = maxNumCompThreads;

% common stream
RAW = load_raw_recording(cfg, subject, task);
qc.events_raw = count_events(RAW);
[COM, EOG, qc.common] = common_stream(RAW, 'all', [], cfg.first_reference);
qc.events_kept = count_events(COM);
clear RAW

% the two arms, from the same input
[A, qc.ica]   = arm_ica(COM, fullfile(cfg.logs, [ base '_picard.log' ]));
[B, qc.gedai] = arm_gedai(COM, 0, true, cfg.nthreads);
check_same(COM, A, 'arm A');
check_same(COM, B, 'arm B');

% identical steps after the branch, applied to the input as well
COMab = after_branch(COM);
Aab   = after_branch(A);
Bab   = after_branch(B);
check_same(COMab, Aab, 'arm A after the branch');
check_same(COMab, Bab, 'arm B after the branch');

% share of the signal each method removed, in the common reference
inputSS = sum(double(COMab.data(:)).^2);
qc.ica.signal_removed   = sum((double(COMab.data(:)) - double(Aab.data(:))).^2) / inputSS;
qc.gedai.signal_removed = sum((double(COMab.data(:)) - double(Bab.data(:))).^2) / inputSS;

pop_saveset(COM,   'filename', [ base '_desc-branch_eeg.set' ], 'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(COMab, 'filename', [ base '_desc-common_eeg.set' ], 'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(Aab,   'filename', [ base '_desc-ica_eeg.set' ],    'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(Bab,   'filename', [ base '_desc-gedai_eeg.set' ],  'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(EOG,   'filename', [ base '_desc-eog_eeg.set' ],    'filepath', outdir, 'savemode', 'twofiles');

% checks done once, on the pilot recording (docs/parameters.md section 14)
if strcmp(mode, 'pilot')
    A2 = arm_ica(COM, fullfile(cfg.logs, [ base '_picard_repeat.log' ]));
    qc.pilot.ica_repeat_max_abs_diff_uV = max(abs(double(A.data(:)) - double(A2.data(:))));
    B2 = arm_gedai(COM, 0, true, cfg.nthreads);
    qc.pilot.gedai_repeat_max_abs_diff_uV = max(abs(double(B.data(:)) - double(B2.data(:))));
    % GEDAI without parallel computing: same result?
    [B3, qcB3] = arm_gedai(COM, 0, false, cfg.nthreads);
    difference = double(B.data) - double(B3.data);
    qc.pilot.gedai_not_parallel = qcB3;
    qc.pilot.gedai_not_parallel_max_abs_diff_uV  = max(abs(difference(:)));
    qc.pilot.gedai_not_parallel_rms_diff_uV      = sqrt(mean(difference(:).^2));
    qc.pilot.gedai_not_parallel_share_of_samples_differing = mean(any(abs(difference) > 1e-6, 1));
    qc.pilot.gedai_not_parallel_correlation      = corr(double(B.data(:)), double(B3.data(:)));
    qc.pilot.gedai_rms_uV = sqrt(mean(double(B.data(:)).^2));
    % is the difference a matter of numerical threads? Workers of the pool use one thread.
    maxNumCompThreads(1);
    [B4, qcB4] = arm_gedai(COM, 0, false, cfg.nthreads);
    maxNumCompThreads(cfg.nthreads);
    qc.pilot.gedai_not_parallel_one_thread_thresholds = qcB4.artifact_threshold_per_band;
    qc.pilot.gedai_not_parallel_one_thread_max_abs_diff_with_parallel_uV = max(abs(double(B.data(:)) - double(B4.data(:))));
    qc.pilot.gedai_not_parallel_one_thread_max_abs_diff_with_four_threads_uV = max(abs(double(B3.data(:)) - double(B4.data(:))));
    qc.pilot.data_rms_uV = sqrt(mean(double(COM.data(:)).^2));
end

qc.seconds_all = toc(tAll);
json = jsonencode(qc, 'PrettyPrint', true);
targets = { fullfile(outdir, [ base '_qc.json' ]) };
if strcmp(mode, 'pilot')
    qcdir = fullfile(repo, 'results', 'qc', 'pilot');
    if ~exist(qcdir, 'dir'), mkdir(qcdir); end
    targets{end + 1} = fullfile(qcdir, [ base '_qc.json' ]);
end
for iTarget = 1:numel(targets)
    fid = fopen(targets{iTarget}, 'w');
    fwrite(fid, json);
    fclose(fid);
end
fprintf('RUN_RECORDING_DONE %s %.0f s\n', base, qc.seconds_all);
