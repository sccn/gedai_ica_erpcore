function guard = study_eeglab_options(cfg, nativeica)
% Match the precision of the archived run without editing the user's settings.
% EEGLAB reads EEGOPTION_PATH from icadefs.m. Use a process-local copy of
% that script from the pinned installation. Hold the returned guard for the
% lifetime of the requested settings. See docs/decisions.md, December 23.

standard = ~nativeica;
folder = tempname;
mkdir(folder);
guard = onCleanup(@() release_options(folder));

source = fullfile(cfg.software, 'eeglab', 'functions', 'sigprocfunc', 'icadefs.m');
target = fullfile(folder, 'icadefs.m');
copyfile(source, target);
fid = fopen(target, 'a');
assert(fid >= 0, 'Cannot configure the study copy of icadefs');
fprintf(fid, '\nEEGOPTION_PATH = fileparts(mfilename(''fullpath''));\n');
fclose(fid);

% eeglab_options loads eeg_optionsbackup before the local overrides.
fid = fopen(fullfile(folder, 'eeg_options.m'), 'w');
assert(fid >= 0, 'Cannot write study EEGLAB options');
fprintf(fid, 'option_single = %d;\noption_savetwofiles = %d;\noption_saveasstruct = %d;\n', ...
    standard, standard, standard);
fclose(fid);
addpath(folder, '-begin');
eeglab_options;
assert(strcmp(which('icadefs'), target) && option_single == standard && ...
    option_savetwofiles == standard && option_saveasstruct == standard && ...
    option_computeica && option_scaleicarms, 'EEGLAB options differ from the archived run');
end

function release_options(folder)
if any(strcmp(strsplit(path, pathsep), folder)), rmpath(folder); end
if isfolder(folder), rmdir(folder, 's'); end
end
