function [EEG, qc] = arm_ica(EEG, logfile)
% ARM_ICA - arm A of the study: Picard ICA in Infomax mode, ICLabel, removal of the
% components labelled Muscle or Eye with probability 0.90 or more
% (docs/parameters.md section 5).
%
% Usage:
%   >> [EEGA, qc] = arm_ica(EEG, logfile);
%
% Inputs:
%   EEG     - output of common_stream (EEG.etc.study.rank holds the checked rank)
%   logfile - text file that receives the Picard log, the only trace of convergence,
%             and the messages of ICLabel
%
% Outputs:
%   EEG - cleaned dataset, same samples and channels. The ICA matrices, the ICLabel
%         probabilities and the flags are kept in EEG.etc.study.ica, and the ICA
%         fields of the dataset are emptied.
%   qc  - numbers for the quality check

dataRank = EEG.etc.study.rank;
maxiter  = 500;
rng(20261126, 'twister');

% Picard, Infomax mode ('standard'), 500 iterations at most, rank passed explicitly
tStart = tic;
picardLog = evalc('EEG = pop_runica(EEG, ''icatype'', ''picard'', ''mode'', ''standard'', ''maxiter'', maxiter, ''pca'', dataRank);');
qc.seconds_ica = toc(tStart);
iterations = regexp(picardLog, 'iteration (\d+), gradient norm = ([0-9.eE+-]+)', 'tokens');
if isempty(iterations), error('arm_ica:log', 'No iteration found in the Picard log:\n%s', picardLog); end
qc.rank                 = dataRank;
qc.n_components         = size(EEG.icaweights, 1);
qc.picard_iterations    = str2double(iterations{end}{1});
qc.picard_gradient_norm = str2double(iterations{end}{2});
qc.picard_reached_limit = qc.picard_iterations >= maxiter;
if qc.n_components ~= dataRank, error('arm_ica:rank', '%d components for rank %d', qc.n_components, dataRank); end

% ICLabel, standard classifier
tStart = tic;
iclabelLog = evalc('EEG = pop_iclabel(EEG, ''default'');');
qc.seconds_iclabel   = toc(tStart);
qc.iclabel_compiled  = isempty(strfind(iclabelLog, 'uncompiled'));
fid = fopen(logfile, 'w');
fwrite(fid, [ picardLog newline '=== ICLabel' newline iclabelLog ]);
fclose(fid);
rng(20261126, 'twister'); % ICLabel reseeds the generator from the clock
classes = EEG.etc.ic_classification.ICLabel.classes;
if ~isequal(classes(2:3), { 'Muscle' 'Eye' }), error('arm_ica:classes', 'Unexpected ICLabel class order'); end
p = double(EEG.etc.ic_classification.ICLabel.classifications);

% flags: Muscle or Eye at 0.90 or more, set directly (pop_icflag tests > 0.9 and < 1)
isMuscle = p(:,2) >= 0.9;
isEye    = p(:,3) >= 0.9;
flags    = isMuscle | isEye;
strict   = (p(:,2) > 0.9 & p(:,2) < 1) | (p(:,3) > 0.9 & p(:,3) < 1);
qc.n_removed            = sum(flags);
qc.n_removed_muscle     = sum(isMuscle);
qc.n_removed_eye        = sum(isEye);
qc.n_flag_rules_differ  = sum(flags ~= strict);
qc.iclabel_probabilities = p;
qc.iclabel_classes       = classes;

ica = struct('icaweights', EEG.icaweights, 'icasphere', EEG.icasphere, 'icawinv', EEG.icawinv, ...
    'classifications', p, 'flags', flags);

% removal: the data become the projection of the kept components. With no flagged
% component the data are left untouched.
tStart = tic;
if any(flags)
    EEG.reject.gcompreject = flags;
    EEG = pop_subcomp(EEG, find(flags)', 0);
end
qc.seconds_removal = toc(tStart);
qc.seconds_total   = qc.seconds_ica + qc.seconds_iclabel + qc.seconds_removal;

% the ICA fields are emptied: later steps (interpolation, reference) act on data only
EEG.icaweights  = [];
EEG.icasphere   = [];
EEG.icawinv     = [];
EEG.icaact      = [];
EEG.icachansind = [];
EEG.etc = rmfield(EEG.etc, 'ic_classification');
EEG.etc.study.ica = ica;
EEG.setname = [ EEG.setname ' ICA' ];
