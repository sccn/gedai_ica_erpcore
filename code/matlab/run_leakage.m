function qc = run_leakage(subject, cfg)
% RUN_LEAKAGE - the "sealed" versions of both cleaning arms for the leakage test on
% N170 (docs/parameters.md section 11, after m4d/src/latent_leak/). The input of the two
% arms (desc-branch of the main analysis) is cut into 5 contiguous segments of equal
% length, which are the 5 folds. For each fold:
%   arm A - Picard and the ICLabel flags are fitted on the 4 training segments, and the
%           flagged components are removed from the whole recording with that model;
%   arm B - GEDAI is run on the 4 training segments and, apart, on the test segment
%           (it has no fitted model to transfer).
% Each fold gives one recording per arm, with the samples and events of the input, so
% the decoder trains and tests on data that never met in the cleaning step. The
% "leaky" versions are the files of the main analysis (desc-ica and desc-gedai).
%
% Usage (on the compute server, through code/run_matlab.sh):
%   >> run_leakage('sub-001');
%
% Inputs:
%   subject - 'sub-001' to 'sub-040'
%   cfg     - optional, output of study_setup (run_batch.m calls it once for all)
%
% Files written in <derivatives>/leakage/<subject>/, continuous, 256 Hz, 30 channels,
% average reference (k is the fold, 1 to 5):
%   <subject>_task-N170_desc-icasealed<k>_eeg.set    arm A with the model of fold k
%   <subject>_task-N170_desc-gedaisealed<k>_eeg.set  arm B of fold k
%   <subject>_task-N170_leakage_qc.json              the segments and the numbers of each fold

if nargin < 2, cfg = study_setup(); end
task   = 'N170';
nFolds = 5;
base   = sprintf('%s_task-%s', subject, task);
outdir = fullfile(cfg.derivatives, 'leakage', subject);
if ~exist(outdir, 'dir'), mkdir(outdir); end
tAll = tic;

COM   = pop_loadset('filename', [ base '_desc-branch_eeg.set' ], 'filepath', fullfile(cfg.derivatives, subject));
edges = round(linspace(0, COM.pnts, nFolds + 1));

qc.subject  = subject;
qc.task     = task;
qc.variant  = cfg.variant;
qc.started  = char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z'''));
qc.threads  = maxNumCompThreads;
qc.pnts     = COM.pnts;
qc.nbchan   = COM.nbchan;
qc.segments = [ edges(1:end - 1)' + 1, edges(2:end)' ]; % first and last sample of each segment, 1-based

for k = 1:nFolds
    test   = qc.segments(k, :);
    inTest = false(1, COM.pnts);
    inTest(test(1):test(2)) = true;
    TRAIN = pop_select(COM, 'rmpoint', test);
    TEST  = pop_select(COM, 'point', test);
    if ~isequal(TRAIN.data, COM.data(:, ~inTest)) || ~isequal(TEST.data, COM.data(:, inTest))
        error('run_leakage:split', 'Fold %d: the training and test segments are not the samples expected', k);
    end

    % arm A: the model of the training segments, applied to the whole recording
    [Atrain, qcA] = arm_ica(TRAIN, fullfile(cfg.logs, sprintf('%s_picard_sealed%d.log', base, k)));
    ica = Atrain.etc.study.ica;
    A   = COM;
    if any(ica.flags)
        A.icaweights  = ica.icaweights;
        A.icasphere   = ica.icasphere;
        A.icawinv     = ica.icawinv;
        A.icachansind = 1:A.nbchan;
        A.icaact      = [];
        A = pop_subcomp(A, find(ica.flags)', 0);
        A.icaweights  = [];
        A.icasphere   = [];
        A.icawinv     = [];
        A.icaact      = [];
        A.icachansind = [];
    end
    % on the training samples the result must be what arm_ica returned for them
    difference = max(abs(double(A.data(:, ~inTest)) - double(Atrain.data)), [], 'all');
    if difference > 1e-3
        error('run_leakage:model', 'Fold %d: the model applied to the whole recording differs from arm A on the training samples by %g microvolts', k, difference);
    end
    A.setname = sprintf('%s ICA sealed fold %d', COM.setname, k);
    check_same(COM, A, sprintf('arm A sealed, fold %d', k));

    % arm B: GEDAI apart on the training segments and on the test segment
    rng(20261126, 'twister');
    [Btrain, qcBtrain] = arm_gedai(TRAIN, 0, true, cfg.nthreads);
    rng(20261126, 'twister');
    [Btest, qcBtest] = arm_gedai(TEST, 0, true, cfg.nthreads);
    B = COM;
    B.data(:, ~inTest) = Btrain.data;
    B.data(:, inTest)  = Btest.data;
    B.ref     = Btrain.ref; % GEDAI returns its own average reference, as in the main run
    B.setname = sprintf('%s GEDAI sealed fold %d', COM.setname, k);
    check_same(COM, B, sprintf('arm B sealed, fold %d', k));

    % section 7, as for the main analysis
    Aab = after_branch(A);
    Bab = after_branch(B);
    pop_saveset(Aab, 'filename', sprintf('%s_desc-icasealed%d_eeg.set', base, k),   'filepath', outdir, 'savemode', 'twofiles');
    pop_saveset(Bab, 'filename', sprintf('%s_desc-gedaisealed%d_eeg.set', base, k), 'filepath', outdir, 'savemode', 'twofiles');

    fold.test_samples                = test;
    fold.ica_n_removed               = qcA.n_removed;
    fold.ica_n_removed_muscle        = qcA.n_removed_muscle;
    fold.ica_n_removed_eye           = qcA.n_removed_eye;
    fold.picard_iterations           = qcA.picard_iterations;
    fold.picard_reached_limit        = qcA.picard_reached_limit;
    fold.ica_train_max_abs_diff_uV   = difference;
    fold.gedai_train_thresholds      = qcBtrain.artifact_threshold_per_band;
    fold.gedai_train_mean_enova      = qcBtrain.mean_enova;
    fold.gedai_test_thresholds       = qcBtest.artifact_threshold_per_band;
    fold.gedai_test_mean_enova       = qcBtest.mean_enova;
    qc.folds(k) = fold;
end

qc.seconds_all = toc(tAll);
fid = fopen(fullfile(outdir, [ base '_leakage_qc.json' ]), 'w');
fwrite(fid, jsonencode(qc, 'PrettyPrint', true));
fclose(fid);
fprintf('RUN_LEAKAGE_DONE %s %.0f s\n', base, qc.seconds_all);
