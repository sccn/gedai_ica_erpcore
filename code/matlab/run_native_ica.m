function qc = run_native_ica(subject, task, cfg)
% RUN_NATIVE_ICA - one recording through ICA and ICLabel without any rejection of data,
% the post hoc arm asked by the senior author on December 17, 2026 (docs/decisions.md, entry of that
% date). The input is the input of the native GEDAI pipeline (run_native_gedai.m):
% events, 256 Hz, the 30 scalp channels, the 0.5 Hz high-pass, no DC removal, no
% clean_rawdata, then the average reference of the 30 channels. These steps are computed
% again and checked against the saved filtered-only file (desc-nativeinput), and the ICA
% then runs on the data of that saved file, the data the arm is compared with (decision
% entry of December 17, 2026, point 10). Then arm A unchanged (arm_ica.m:
% Picard in Infomax mode, ICLabel, Muscle or Eye at 0.90 or more removed), then the
% steps of section 7. No sample and no channel is removed. When no component is
% flagged the output is the input, bit for bit.
%
% Usage (on the compute server, through code/run_matlab.sh):
%   >> run_native_ica('sub-001', 'P3');
%
% Inputs:
%   subject - 'sub-001' to 'sub-040'
%   task    - 'flankers', 'MMN', 'N170', 'N2pc', 'N400' or 'P3'
%   cfg     - optional, output of study_setup (run_batch.m calls it once for all)
%
% Files written in <root>/derivatives/<subject>/, continuous, 256 Hz:
%   <subject>_task-<task>_desc-nativeica_eeg.set  after ICA, 30 channels, average reference
%   <subject>_task-<task>_desc-nativeica_qc.json  the quality numbers of the recording
% and the Picard log in <root>/logs/<subject>_task-<task>_nativeica_picard.log.
% The files of run_native_gedai.m (nativeinput, nativegedai, nativeeog) are read only.

if nargin < 3, cfg = study_setup(); end
% This later arm used double precision and stored the array in the .set file.
% Restore the main study options on return, including on errors.
options_guard = study_eeglab_options(cfg, true); %#ok<NASGU>
base   = sprintf('%s_task-%s', subject, task);
outdir = fullfile(cfg.derivatives_native, subject);
if ~exist(outdir, 'dir'), error('run_native_ica:folder', 'No folder %s: run_native_gedai first', outdir); end
if ~exist(cfg.logs, 'dir'), mkdir(cfg.logs); end
tAll = tic;

qc.subject  = subject;
qc.task     = task;
qc.pipeline = 'ICA and ICLabel without rejection';
qc.started  = char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z'''));
qc.matlab   = version;
qc.threads  = maxNumCompThreads;

RAW = load_raw_recording(cfg, subject, task);
qc.events_raw = count_events(RAW);
[IN, ~, qc.common] = common_stream(RAW, 'native');
qc.events_kept = count_events(IN);
clear RAW

% average reference of the 30 channels: the filtered-only data, input of the ICA
INab = after_branch(IN);
clear IN

% it must be the file that run_native_gedai.m saved from the same steps
SAVED = pop_loadset('filename', [ base '_desc-nativeinput_eeg.set' ], 'filepath', outdir);
check_same(SAVED, INab, 'input against the saved filtered-only file');
qc.input_max_abs_diff_with_saved_uV = max(abs(double(SAVED.data(:)) - double(INab.data(:))));
qc.input_rms_uV = sqrt(mean(double(INab.data(:)).^2));
% The steps computed again differ from the saved file by rounding: about 0.001 microvolt
% for a signal of about 19 microvolts RMS, measured on the 240 recordings on December 17,
% 2026 (1e-4 of the RMS, the first tolerance, sat in the middle of these values). Another
% filter, reference or sample would differ by the size of the signal: stop above 1%.
if qc.input_max_abs_diff_with_saved_uV > 1e-2 * qc.input_rms_uV
    error('run_native_ica:input', 'The input differs from the saved filtered-only file by up to %g microvolts', qc.input_max_abs_diff_with_saved_uV);
end
% the ICA runs on the saved data, so that what it removes is exactly the saved
% filtered-only file minus the output
if ~isequal(class(SAVED.data), class(INab.data)) || ~isequal(size(SAVED.data), size(INab.data))
    error('run_native_ica:input', 'The saved filtered-only file has another class or size than the input computed again');
end
INab.data = SAVED.data;
qc.input_is_saved_file = true;
clear SAVED

% rank, with the rule of step 10 of the common stream. Nothing was removed here, so a
% rank below 29 is recorded and passed to Picard, and is not a failure.
covariance  = cov(double(INab.data'));
eigenvalues = sort(eig(covariance));
qc.rank_eig = sum(eigenvalues > 1e-7);
qc.rank_svd = rank(double(INab.data));
qc.rank     = min(qc.rank_eig, qc.rank_svd);
% Data in average reference of 30 channels have 29 dimensions at most. In a recording
% with a channel of very large amplitude (samples of 30,000 to 500,000 microvolts, which
% nothing removes here), the rounding of single precision leaves a 30th eigenvalue of
% 1e-7 to 1e-5, against about 3 for the 29th: the rule counts it, and it is not a
% dimension of the data (decision entry of December 17, 2026, point 11). The rank is
% then 29. A 30th eigenvalue that is not that small still stops the recording.
qc.eigenvalue_smallest = eigenvalues(1);
qc.eigenvalue_next     = eigenvalues(2);
qc.rank_capped         = qc.rank == INab.nbchan && eigenvalues(1) < 1e-4 * eigenvalues(2);
if qc.rank_capped, qc.rank = INab.nbchan - 1; end
if qc.rank > INab.nbchan - 1 || qc.rank < 2
    error('run_native_ica:rank', 'Rank %d (eigenvalues %d, rank() %d) for %d channels in average reference', ...
        qc.rank, qc.rank_eig, qc.rank_svd, INab.nbchan);
end
INab.etc.study.rank = qc.rank;

% arm A, unchanged
[A, qc.ica] = arm_ica(INab, fullfile(cfg.logs, [ base '_nativeica_picard.log' ]));
check_same(INab, A, 'ICA without rejection');

% the output differs from the input by the back-projection of the flagged components only
ica     = A.etc.study.ica;
removed = double(INab.data) - double(A.data);
if any(ica.flags)
    activations = double(ica.icaweights(ica.flags, :)) * double(ica.icasphere) * double(INab.data);
    removed     = removed - double(ica.icawinv(:, ica.flags)) * activations;
    clear activations
end
qc.ica.removal_max_abs_error_uV = max(abs(removed(:)));
clear removed

% section 7 for the output: 30 channels, average reference. When nothing was removed
% the data are the input, already in that reference: a second average reference would
% only add rounding noise, and the control that decodes the removed signal
% (run_decoding.py, removed_nativeica) tests for an exact zero.
if qc.ica.n_removed > 0
    Aab = after_branch(A);
else
    Aab = A;
    if ~isequal(Aab.data, INab.data), error('run_native_ica:untouched', 'No component removed, but the data changed'); end
end
check_same(INab, Aab, 'ICA without rejection after the branch');

% share of the signal removed, in the common reference
inputSS = sum(double(INab.data(:)).^2);
qc.ica.signal_removed = sum((double(INab.data(:)) - double(Aab.data(:))).^2) / inputSS;

pop_saveset(Aab, 'filename', [ base '_desc-nativeica_eeg.set' ], 'filepath', outdir, 'savemode', 'onefile');

qc.seconds_all = toc(tAll);
fid = fopen(fullfile(outdir, [ base '_desc-nativeica_qc.json' ]), 'w');
fwrite(fid, jsonencode(qc, 'PrettyPrint', true));
fclose(fid);
fprintf('RUN_NATIVE_ICA_DONE %s %.0f s\n', base, qc.seconds_all);
