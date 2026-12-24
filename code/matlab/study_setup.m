function cfg = study_setup()
% STUDY_SETUP - MATLAB path and fixed settings of the GEDAI versus ICA study.
%
% Usage:
%   >> cfg = study_setup();
%
% Every MATLAB step of the study starts with this call (docs/parameters.md, end of
% section 4). It resets the path to MATLAB's own, adds the pinned EEGLAB with its
% plugins, Picard and GEDAI from <root>/software, and checks that each function of
% the pipeline comes from that folder. It stops if a graphics card is visible:
% start MATLAB with CUDA_VISIBLE_DEVICES empty (code/run_matlab.sh does it).
%
% The environment variable GEDAI_VARIANT chooses the controlled pipeline
% (docs/decisions.md, November 27, 2026, loss count, entry 3):
%   'written' (default)  the pipeline of the parameter file, outputs in derivatives/
%   'noreference'        the same without the average reference before clean_rawdata
%                        (step 6), outputs in derivatives_noreference/
% The native GEDAI pipeline does not depend on it and always writes in derivatives/.
%
% Output:
%   cfg - structure with the folders (root, software, data, derivatives,
%         derivatives_native, logs), the variant, the number of threads and the
%         functions checked

root = getenv('GEDAI_ROOT');
if isempty(root), root = '/mnt/v1/arno/project_gedai'; end
cfg.root        = root;
cfg.software    = fullfile(root, 'software');
cfg.data        = fullfile(root, 'data', 'nm000132');
cfg.derivatives_native = fullfile(root, 'derivatives');
cfg.logs        = fullfile(root, 'logs');
cfg.variant     = getenv('GEDAI_VARIANT');
if isempty(cfg.variant), cfg.variant = 'written'; end
switch cfg.variant
    case 'written',     cfg.first_reference = true;  cfg.derivatives = fullfile(root, 'derivatives');
    case 'noreference', cfg.first_reference = false; cfg.derivatives = fullfile(root, 'derivatives_noreference');
    otherwise, error('study_setup:variant', 'Unknown GEDAI_VARIANT "%s"', cfg.variant);
end
cfg.nthreads    = 4;

% no result may depend on the graphics card (clean_rawdata and GEDAI both try it)
try
    ngpu = gpuDeviceCount;
catch
    ngpu = 0;
end
if ngpu > 0
    error('study_setup:gpuVisible', ...
        'A graphics card is visible to MATLAB. Start MATLAB with CUDA_VISIBLE_DEVICES empty.');
end
maxNumCompThreads(cfg.nthreads);

% path: MATLAB's own, then the pinned software only
studycode = fileparts(mfilename('fullpath'));
restoredefaultpath;
addpath(studycode);
addpath(fullfile(cfg.software, 'eeglab'));
evalc('eeglab(''nogui'')'); % adds the functions and the plugins of plugins/
addpath(fullfile(cfg.software, 'picard', 'matlab_octave'));
addpath(fullfile(cfg.software, 'GEDAI-master'));
addpath(fullfile(cfg.software, 'GEDAI-master', 'auxiliaries'));

% every function of the pipeline must come from the pinned software
funcs = { 'eeglab' 'pop_loadset' 'pop_resample' 'pop_select' 'pop_rmbase' 'pop_reref' ...
    'pop_interp' 'pop_eegfiltnew' 'firfilt' 'pop_clean_rawdata' 'clean_artifacts' ...
    'pop_runica' 'picard' 'pop_iclabel' 'iclabel' 'pop_subcomp' 'GEDAI' 'SENSAI' };
cfg.functions = cell(numel(funcs), 2);
for iFunc = 1:numel(funcs)
    location = which(funcs{iFunc});
    if ~strncmp(location, cfg.software, length(cfg.software))
        error('study_setup:wrongPath', 'Function %s comes from "%s", not from %s', ...
            funcs{iFunc}, location, cfg.software);
    end
    cfg.functions(iFunc, :) = { funcs{iFunc} location };
end

% Keep the November settings local to this configuration. The extra ICA
% comparison temporarily overrides them inside run_native_ica.
cfg.options_guard = study_eeglab_options(cfg, false);
