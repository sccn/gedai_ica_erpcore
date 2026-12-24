function qc = run_native_gedai(subject, task, cfg)
% RUN_NATIVE_GEDAI - one recording through the native GEDAI pipeline of the secondary
% analysis (docs/parameters.md section 10): events, 256 Hz and the 30 scalp channels as
% in the common stream, the same 0.5 Hz high-pass, no DC removal, no reference and no
% clean_rawdata before GEDAI, then GEDAI with every default (0.1 Hz low-cut), then the
% steps of section 7. No sample and no channel is removed.
%
% Usage (on the compute server, through code/run_matlab.sh):
%   >> run_native_gedai('sub-001', 'P3');
%
% Inputs:
%   subject - 'sub-001' to 'sub-040'
%   task    - 'flankers', 'MMN', 'N170', 'N2pc', 'N400' or 'P3'
%   cfg     - optional, output of study_setup (run_batch.m calls it once for all)
%
% Files written in <root>/derivatives/<subject>/, all continuous, 256 Hz:
%   <subject>_task-<task>_desc-nativeinput_eeg.set  input of GEDAI, 30 channels, average reference
%   <subject>_task-<task>_desc-nativegedai_eeg.set  after GEDAI, 30 channels, average reference
%   <subject>_task-<task>_desc-nativeeog_eeg.set    two bipolar EOG channels, same samples
%   <subject>_task-<task>_desc-nativegedai_qc.json  the quality numbers of the recording

if nargin < 3, cfg = study_setup(); end
base   = sprintf('%s_task-%s', subject, task);
outdir = fullfile(cfg.derivatives_native, subject);
if ~exist(outdir, 'dir'), mkdir(outdir); end
tAll = tic;

qc.subject  = subject;
qc.task     = task;
qc.pipeline = 'native GEDAI';
qc.started  = char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z'''));
qc.matlab   = version;
qc.threads  = maxNumCompThreads;

RAW = load_raw_recording(cfg, subject, task);
qc.events_raw = count_events(RAW);
[IN, EOG, qc.common] = common_stream(RAW, 'native');
qc.events_kept = count_events(IN);
clear RAW

% GEDAI with its defaults: low-cut 0.1 Hz, its own average reference inside
rng(20261126, 'twister');
[B, qc.gedai] = arm_gedai(IN, 0.1, true, cfg.nthreads);
check_same(IN, B, 'native GEDAI');

% section 7 for the input and the output: 30 channels, average reference
INab = after_branch(IN);
Bab  = after_branch(B);
check_same(INab, Bab, 'native GEDAI after the branch');

% share of the signal removed, in the common reference. It includes what the 0.1 Hz
% low-cut of GEDAI removed from data already high-passed at 0.5 Hz.
inputSS = sum(double(INab.data(:)).^2);
qc.gedai.signal_removed = sum((double(INab.data(:)) - double(Bab.data(:))).^2) / inputSS;

pop_saveset(INab, 'filename', [ base '_desc-nativeinput_eeg.set' ], 'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(Bab,  'filename', [ base '_desc-nativegedai_eeg.set' ], 'filepath', outdir, 'savemode', 'twofiles');
pop_saveset(EOG,  'filename', [ base '_desc-nativeeog_eeg.set' ],   'filepath', outdir, 'savemode', 'twofiles');

qc.seconds_all = toc(tAll);
fid = fopen(fullfile(outdir, [ base '_desc-nativegedai_qc.json' ]), 'w');
fwrite(fid, jsonencode(qc, 'PrettyPrint', true));
fclose(fid);
fprintf('RUN_NATIVE_GEDAI_DONE %s %.0f s\n', base, qc.seconds_all);
