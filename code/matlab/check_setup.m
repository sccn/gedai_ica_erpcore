% CHECK_SETUP - phase 2 check of the MATLAB side of the study, run on the compute server:
%   bash code/run_matlab.sh check_setup
% Prints the versions and settings actually in use to env/matlab_setup.txt (in the
% repository clone). Reads the header of one recording only, computes nothing.

cfg = study_setup();
repo = fileparts(fileparts(fileparts(which('study_setup'))));
outfile = fullfile(repo, 'env', 'matlab_setup.txt');
if exist(outfile, 'file'), delete(outfile); end
diary(outfile);

fprintf('MATLAB side of the study, checked %s on %s\n', char(datetime('now', 'TimeZone', 'UTC', 'Format', 'yyyy-MM-dd''T''HH:mm:ss''Z''')), strtrim(evalc('system(''hostname'');')));
fprintf('MATLAB %s\n', version);
v = ver;
for iVer = 1:numel(v)
    fprintf('  toolbox: %s %s %s\n', v(iVer).Name, v(iVer).Version, v(iVer).Release);
end
fprintf('threads: %d, graphics cards visible: 0 (checked by study_setup)\n', maxNumCompThreads);

fprintf('\nEEGLAB version string: %s\n', eeg_getversion);
% version declared by each plugin, read in its own file
plugdir = fullfile(cfg.software, 'eeglab', 'plugins');
versfiles = { 'clean_rawdata' fullfile(plugdir, 'clean_rawdata', 'eegplugin_clean_rawdata.m')
              'firfilt'       fullfile(plugdir, 'firfilt', 'eegplugin_firfilt.m')
              'ICLabel'       fullfile(plugdir, 'ICLabel', 'eegplugin_iclabel.m')
              'GEDAI'         fullfile(cfg.software, 'GEDAI-master', 'eegplugin_GEDAI.m') };
for iPlugin = 1:size(versfiles, 1)
    tok = regexp(fileread(versfiles{iPlugin, 2}), 'vers\s*=\s*''([^'']*)''', 'tokens', 'once');
    if isempty(tok), tok = { 'not declared in the file' }; end
    fprintf('  plugin %s: %s\n', versfiles{iPlugin, 1}, tok{1});
end
fprintf('  plugin EEG-BIDS: %s\n', bids_matlab_tools_ver);
fprintf('  GEDAI.m header: %s\n', strtrim(regexp(fileread(fullfile(cfg.software, 'GEDAI-master', 'GEDAI.m')), '[^\n]*[Vv]ersion[^\n]*|[^\n]*v ?1\.[0-9][^\n]*', 'match', 'once')));
fprintf('  Picard: %s\n', strtrim(regexp(fileread(fullfile(cfg.software, 'picard', 'picard', '__init__.py')), '__version__[^\n]*', 'match', 'once')));

fprintf('\nfunctions of the pipeline and where they come from:\n');
for iFunc = 1:size(cfg.functions, 1)
    fprintf('  %-20s %s\n', cfg.functions{iFunc, :});
end

% EEGLAB options in force (they come from ~/eeg_options.m when that file exists)
eeglab_options;
fprintf('\nEEGLAB options: option_single = %d, option_computeica = %d, option_scaleicarms = %d, option_savetwofiles = %d\n', ...
    option_single, option_computeica, option_scaleicarms, option_savetwofiles);
homeopt = fullfile(getenv('HOME'), 'eeg_options.m');
fprintf('user option file %s exists: %d\n', homeopt, exist(homeopt, 'file') == 2);

% things the pipeline needs
fprintf('\nyulewalk (ASR, Signal Processing Toolbox): %s\n', which('yulewalk'));
fprintf('resample (Signal Processing Toolbox): %s\n', which('resample'));
fprintf('modwt (Wavelet Toolbox, not installed if empty): %s\n', which('modwt'));
fprintf('GEDAI own wavelet code: %s\n', which('modwt_custom'));
mexfile = fullfile(plugdir, 'ICLabel', 'matconvnet', 'matlab', 'mex', [ 'vl_nnconv.' mexext ]);
fprintf('ICLabel compiled network code %s exists: %d (ICLabel adds it to the path when it runs)\n', mexfile, exist(mexfile, 'file') == 3 || exist(mexfile, 'file') == 2);
fprintf('ICLabel network file: %s\n', which('netICL.mat'));
fprintf('GEDAI leadfield file: %s\n', which('fsavLEADFIELD_4_GEDAI.mat'));

% header of one recording, read without EEGLAB
setfile = fullfile(cfg.data, 'sub-001', 'eeg', 'sub-001_task-P3_eeg.set');
S = load('-mat', setfile, 'EEG');
fprintf('\nheader of %s:\n', setfile);
fprintf('  nbchan %d (%s), srate %d (%s), pnts %d (%s), xmin %g (%s), xmax %g (%s), %d events\n', ...
    S.EEG.nbchan, class(S.EEG.nbchan), S.EEG.srate, class(S.EEG.srate), S.EEG.pnts, class(S.EEG.pnts), ...
    S.EEG.xmin, class(S.EEG.xmin), S.EEG.xmax, class(S.EEG.xmax), numel(S.EEG.event));
fprintf('  event type class %s, latency classes: %s\n', class(S.EEG.event(1).type), ...
    strjoin(unique(arrayfun(@(e) class(e.latency), S.EEG.event, 'UniformOutput', false)), ' '));
fprintf('  channels: %s\n', strjoin({ S.EEG.chanlocs.labels }, ' '));
fprintf('  channels with coordinates in the file: %d of %d\n', sum(~cellfun(@isempty, { S.EEG.chanlocs.X })), numel(S.EEG.chanlocs));
% does EEGLAB read the file as it is?
try
    evalc('EEG = pop_loadset(''filename'', setfile, ''loadmode'', ''info'');');
    fprintf('  pop_loadset reads the file as it is: yes\n');
catch err
    fprintf('  pop_loadset reads the file as it is: NO, "%s" (%s line %d)\n', strrep(err.message, newline, ' '), err.stack(1).name, err.stack(1).line);
end
fprintf('CHECK_SETUP_DONE\n');
diary off
