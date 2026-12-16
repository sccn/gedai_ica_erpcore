# EEGLAB preprocessing parameters, as read in the code at the pinned commits

Read only. No MATLAB was run. Every value below was read in the files on disk on 2026-11-26.

- EEGLAB root: `temp/sources/eeglab`, HEAD `16cc13212f189403fea4f49f41635027a2327259` (commit date 2026-11-25 22:54:37 -0800), confirmed with `git rev-parse HEAD`.
- Submodules confirmed with `git submodule status`: clean_rawdata `85eab7d22f00f1ed36392c96eb0774752d62bd11`, firfilt `ff8227f85816364e5cd26d9d22665091be4ead17`, ICLabel `644578bd34c77262ab5563ae4af5fb7269ccc81c`, EEG-BIDS `ea4df87b18634128ba6c315d9d54c85a3dac5dfb`.
- Paths are relative to the EEGLAB root. Quotes are verbatim, trimmed of leading spaces. Inside tables, `\|` stands for the MATLAB character `|`.
- "Derived" marks a value computed by hand from the quoted code, not a value written in the code.
- Source credibility: code at the pinned commit 10/10 (primary source). Help text in the same files 7/10 (it disagrees with the code in three places, listed at the end). `AGENTS.md` and plugin `README.md` 6/10 (documentation, partly out of date).

## 1. Versions

| parameter | value at pinned commit | source |
|---|---|---|
| EEGLAB version string | `'dev'` (no numeric version at this commit) | `functions/adminfunc/eeg_getversion.m:44` `vers        = 'dev';` |
| EEGLAB release date string | `'10-Sep-2026 14:55:42'` | `functions/adminfunc/eeg_getversion.m:45` `releaseDate = '10-Sep-2026 14:55:42'; % unix date -> date +"%d-%b-%y %T"` |
| Contents.m | no version, points to eeg_getversion | `Contents.m:2` `% Version - see eeg_getversion()` |
| eeglab.m | prints the string of eeg_getversion | `eeglab.m:425` `disp( [ 'EEGLAB v' eeg_getversion ] );` |
| Compiled application project | 2026.0.0 | `eeglab.prj:6` `<param.version>2026.0.0</param.version>` |
| `git describe` 2026.0.0-55-g16cc13212 | NOT FOUND on disk (shallow clone, 1 commit, no tags: `git describe` fails with "No names found") | `git rev-parse --is-shallow-repository` returns `true` |
| clean_rawdata | `'2.11'` | `plugins/clean_rawdata/eegplugin_clean_rawdata.m:32` `vers = '2.11';` |
| clean_rawdata, README history | last entry v2.11 | `plugins/clean_rawdata/README.md:99` `v2.11 - Fix issues when ignoring channels (and not removing portions of data); convert more variables to double precision` |
| clean_rawdata, CITATION.cff | 2.7 (stale) | `plugins/clean_rawdata/CITATION.cff:8` `version: 2.7` |
| ASR reference implementation | 0.13 | `plugins/clean_rawdata/asr-version.txt:1` `0.13` |
| asr_calibrate cache tag | 1.03 | `plugins/clean_rawdata/asr_calibrate.m:80` `% asr_calibrate_version<1.03> -- for the cache` |
| firfilt | `'firfilt2.8'` | `plugins/firfilt/eegplugin_firfilt.m:34` `vers = 'firfilt2.8';` |
| firfilt, changelog.txt | stops at 2.7 (stale) | `plugins/firfilt/changelog.txt:1` `Version 2.7` |
| firfilt, README | v2.8 listed | `plugins/firfilt/README.md:23` `v2.8 - Added usefftfilt option to pop_eegfiltnew()` |
| ICLabel | `'ICLabel1.7'` | `plugins/ICLabel/eegplugin_iclabel.m:21` `vers = 'ICLabel1.7';` |
| ICLabel, README | 1.7 plus one "Pending" change | `plugins/ICLabel/README.md:77` `1.7 - minor fixes including updating documentation` |
| EEG-BIDS | `'10.5'` | `plugins/EEG-BIDS/bids_matlab_tools_ver.m:5` `str = '10.5';` called by `plugins/EEG-BIDS/eegplugin_eegbids.m:14` `vers = bids_matlab_tools_ver;` |
| Submodules not checked out | `plugins/dipfit`, `tutorial_scripts` (empty folders) | `git submodule status` lines start with `-` for both |

## 2. DC removal on continuous data

| parameter | value at pinned commit | source |
|---|---|---|
| Function | `pop_rmbase`, which calls `rmbase` | `functions/popfunc/pop_rmbase.m:62` `function [EEG, com] = pop_rmbase( EEG, timerange, pointrange, chanlist)` |
| Call syntax, whole recording | `EEG = pop_rmbase(EEG, [], []);` (two or more arguments skip the window) | `functions/popfunc/pop_rmbase.m:81` `if nargin < 2` |
| Empty ranges | all points: `pointrange = 1:EEG.pnts` | `functions/popfunc/pop_rmbase.m:169` `pointrange = [1:EEG.pnts];` |
| Channels | all channels unless `chanlist` is given | `functions/popfunc/pop_rmbase.m:77` `chanlist = 1:EEG(1).nbchan;` |
| Continuous data, string event types, no boundary event | one mean per channel over the whole recording | `functions/popfunc/pop_rmbase.m:198` `EEG.data(chanlist,:) = rmbase( EEG.data(chanlist,:), EEG.pnts, pointrange );` |
| Continuous data with boundary events | one mean per channel and per segment between boundaries | `functions/popfunc/pop_rmbase.m:191` `EEG.data(chanlist,tmprange) = rmbase( EEG.data(chanlist,tmprange), length(tmprange), ...` |
| Segment limits | boundary latency rounded after minus 0.5 | `functions/popfunc/pop_rmbase.m:183` `boundaries = round([ tmpevent(boundaries).latency ] -0.5-pointrange(1)+1);` |
| Segment of one sample | set to 0 | `functions/popfunc/pop_rmbase.m:194` `EEG.data(chanlist,tmprange) = 0;` |
| Boundary detection | events whose type starts with 'boundary' | `functions/popfunc/eeg_findboundaries.m:70` `boundaries = strmatch('boundary', { tmpevent.type });` |
| No event, or numeric event types | plain mean per channel over `pointrange` | `functions/popfunc/pop_rmbase.m:202` `tmpmean  = mean(double(EEG.data(indc,pointrange,:)),2);` |
| What rmbase subtracts | the mean of the channel over the given frames, computed in double, NaN values ignored | `functions/sigprocfunc/rmbase.m:108` `rmeans = nan_mean(double(data(c,(e-1)*frames+basevector)'));` |
| Subtraction | data minus that mean (result keeps the class of the data) | `functions/sigprocfunc/rmbase.m:116` `dataout(c,(e-1)*frames+1:e*frames) = data(c,(e-1)*frames+1:e*frames) - rmeans;` |
| NaN handling | NaN samples excluded from the mean | `functions/sigprocfunc/nan_mean.m:53` `out = sum(tmpin, dim) ./ denom;` |
| Side effect | ICA activations cleared | `functions/popfunc/pop_rmbase.m:209` `EEG.icaact = [];` |
| History string | `EEG = pop_rmbase( EEG, [],[]);` | `functions/popfunc/pop_rmbase.m:214` `com = sprintf('EEG = pop_rmbase( EEG, %s);',vararg2str({timerange pointrange}));` |

## 3. Average reference with temporary interpolation of removed channels

| parameter | value at pinned commit | source |
|---|---|---|
| Call syntax | `EEG = pop_reref(EEG, [], 'interpchan', []);` | `functions/popfunc/pop_reref.m:5` `%       >> EEGOUT = pop_reref( EEG, ref, 'key', 'val' ...);` |
| `ref` = `[]` | average reference | `functions/popfunc/pop_reref.m:34` `%   ref         - reference: []             = convert to average reference` |
| `'interpchan'` default | `'off'` | `functions/popfunc/pop_reref.m:260` `if ~isfield(g, 'interpchan') ,   g.interpchan    = 'off'; end` |
| `'interpchan'` accepted values | chanlocs structure, integer array (indices in EEG.urchanlocs), `[]`, `'off'` | `functions/popfunc/pop_reref.m:39` `%   'interpchan'  - [channel location structure \| integer array \| [] \| 'off']` |
| GUI equivalent | checkbox "Interpolate removed channel(s)", unchecked by default | `functions/popfunc/pop_reref.m:233` `if restag.interp == 1, options = { options{:} 'interpchan' [] }; end` |
| `[]` and `EEG.chaninfo.removedchans` exists with a `theta` field | every entry of removedchans is interpolated, whatever its channel type | `functions/popfunc/pop_reref.m:270` `chanlocs2interp = EEG.chaninfo.removedchans;` |
| Entries without coordinates | dropped | `functions/popfunc/pop_reref.m:271` `emptyChans = cellfun(@isempty, { chanlocs2interp.theta });` |
| `[]` and no usable removedchans | fallback: EEG.urchanlocs minus EEG.chanlocs, type 'EEG' only | `functions/popfunc/pop_reref.m:306` `chan2interp = setdiff_bc({EEG.urchanlocs(eegtypeindx0).labels}, {EEG.chanlocs(eegtypeindx1).labels});` |
| Who fills removedchans | `pop_select`, for every removed channel of any type | `functions/popfunc/pop_select.m:652` `EEG.chaninfo.removedchans(end+1).(fields{1}) = EEG.chanlocs(iChan).(fields{1});` |
| Interpolation call | `pop_interp` with `'spherical'` | `functions/popfunc/pop_reref.m:340` `EEG = pop_interp(EEG, chanlocs2interp, 'spherical');` |
| Spherical parameters | lambda 0, m 4, n 7 (Legendre terms 1 to 7) | `functions/popfunc/eeg_interp.m:92` `params = [0 4 7];` |
| Help for these parameters | Perrin et al. 1989 | `functions/popfunc/eeg_interp.m:23` `%                'spherical'     -> lambda=0, m = 4, n =7 (Perin et al., 1989)` |
| Spline solution | pseudo inverse, channel mean removed first then added back | `functions/popfunc/eeg_interp.m:408` `C = pinv([Gelec+eye(size(Gelec))*lambda;ones(1,length(Gelec))]) * values;` |
| Mean added back | yes | `functions/popfunc/eeg_interp.m:419` `allres = allres + repmat(meanvalues, [size(allres,1) 1]);` |
| G function | sum over n of (2n+1)/(n^m (n+1)^m) P_n, divided by 4 pi | `functions/popfunc/eeg_interp.m:444` `g = g + ((2*n+1)/(n^m*(n+1)^m))*squeeze(L(1,:,:));` |
| Interpolation sources | all current channels that have a `theta`, whatever their type | `functions/popfunc/eeg_interp.m:224` `nonemptychans = find(~cellfun('isempty', { chanlocs.theta }));` |
| Position of interpolated channels | appended after the existing channels (existing indices unchanged) | `functions/popfunc/eeg_interp.m:147` `newchanlocs(end+1:end+length(bad_elec)) = bad_elec;` |
| removedchans during interpolation | interpolated entries are deleted from the list | `functions/popfunc/pop_interp.m:228` `EEG.chaninfo.removedchans(ind) = [];` |
| Reference computation | on retained plus interpolated channels | `functions/popfunc/pop_reref.m:354` `[EEG.data, EEG.chanlocs, refchan ] = reref(EEG.data, ref, optionscall{:});` |
| Average reference matrix | identity minus 1/N, N = channels not excluded | `functions/sigprocfunc/reref.m:230` `refmatrix = eye(nchansin)-ones(nchansin)*1/nchansin;` |
| Removal after the reference | interpolated channels removed again, which puts them back in removedchans through pop_select | `functions/popfunc/pop_reref.m:358` `EEG = pop_select(EEG, 'nochannel', interpindx);` |
| `'exclude'` default | none. Excluded channels stay unchanged and are not in the mean | `functions/sigprocfunc/reref.m:184` `chansin   = setdiff_bc([1:dim1], g.exclude);` |
| `'keepref'` default | `'off'` | `functions/popfunc/pop_reref.m:257` `if ~isfield(g, 'keepref'),       g.keepref       = 'off'; end` |
| `'refloc'` default | `[]` | `functions/popfunc/pop_reref.m:259` `if ~isfield(g, 'refloc') ,       g.refloc        = [];    end` |
| `'refloc'` effect | adds the old reference as a channel of zeros before the reference is computed, so it is rebuilt and counted in the mean | `functions/sigprocfunc/reref.m:169` `data(end+length(g.refloc),:) = 0;` |
| `'refloc'` bookkeeping | the channel is taken out of EEG.chaninfo.nodatchans | `functions/popfunc/pop_reref.m:391` `EEG.chaninfo.nodatchans(allinds) = [];` |
| `'refica'` default | `'on'` | `functions/popfunc/pop_reref.m:258` `if ~isfield(g, 'refica'),        g.refica        = 'on'; end` |
| `'huber'` default in reref | `NaN` (plain average) | `functions/sigprocfunc/reref.m:128` `'huber'       'float' []          NaN;` |
| `'huber'` in the GUI | unchecked, threshold field 25 uV | `functions/popfunc/pop_reref.m:180` `{ 'style' 'edit'     'tag' 'huberval' 'string' '25' 'callback' cb_huberref } { 'style' 'text' 'string' 'uV' 'tag' 'scale'} ...` |
| Huber internals | delta 25.0 if empty, tolerance 1e-6, at most 100 iterations, one weight per channel | `functions/sigprocfunc/reref.m:292` `delta = 25.0; % Default threshold if not provided in microvolts` |
| Huber use | only when `ref` is empty and huber is not NaN | `functions/sigprocfunc/reref.m:195` `if ~isnan(g.huber) && isempty(ref)` |
| Other undocumented keys | `addrefchannel` 0, `enforcetype` 0 (set, never used in the file) | `functions/popfunc/pop_reref.m:261` `if ~isfield(g, 'addrefchannel'), g.addrefchannel = 0;     end` |
| History string | `EEG = pop_reref( EEG, [],'interpchan',[]);` | `functions/popfunc/pop_reref.m:486` `com = sprintf('EEG = pop_reref( EEG, %s);', vararg2str({ref, options{:}}));` |
| Data rank, statement in pop_reref.m, reref.m, eeg_interp.m | NOT FOUND (no line computes or mentions rank) | |
| Data rank, statement in repository docs | "reduces rank by 1" | `AGENTS.md:317` `Average reference reduces data rank by 1 (important for ICA dimensionality). Re-reference BEFORE ICA. Multiple average references cancel earlier ones.` |
| Data rank with `'interpchan'`, derived | K retained channels of rank K give rank K minus 1 after the call, but the K retained channels no longer sum to zero | see derivation below |

Derivation of the rank (from the quoted lines, not run). Let x be the K retained channels and A the M by K interpolation matrix. Lines 403 to 419 of `eeg_interp.m` compute A(x minus mean(x)) plus mean(x), so each row of the effective matrix sums to 1. The reference is m = (sum(x) + sum(A x))/(K+M) = w'x, with w'1 = (K+M)/(K+M) = 1. The output is (I minus 1w')x, and (I minus 1w')1 = 0, so one dimension is lost. This holds only when all interpolation sources are inside the referenced set. See the last section for the case with `'exclude'`.

## 4. The 0.5 Hz FIR high-pass with pop_eegfiltnew (firfilt)

| parameter | value at pinned commit | source |
|---|---|---|
| Call syntax | `EEG = pop_eegfiltnew(EEG, 'locutoff', 0.5);` (legacy: `pop_eegfiltnew(EEG, 0.5, [])`) | `plugins/firfilt/pop_eegfiltnew.m:5` `%   >> [EEG, com, b] = pop_eegfiltnew(EEG, 'key', val);` |
| Meaning of `locutoff` | lower edge of the pass band, not the cutoff | `plugins/firfilt/pop_eegfiltnew.m:15` `%   'locutoff'  - [float] lower edge of the frequency pass band (Hz)` |
| `filtorder` default | empty, then the heuristic | `plugins/firfilt/pop_eegfiltnew.m:169` `'filtorder'          'integer'    []            [];` |
| `revfilt` default | 0 | `plugins/firfilt/pop_eegfiltnew.m:170` `'revfilt'            'integer'    [0 1]         0;` |
| `usefft` default | 0 (1 raises an error) | `plugins/firfilt/pop_eegfiltnew.m:171` `'usefft'             'integer'    [0 1]         0;` |
| `usefftfilt` default | 0 | `plugins/firfilt/pop_eegfiltnew.m:172` `'usefftfilt'         'integer'    [0 1]         0;` |
| `minphase` default | 0 | `plugins/firfilt/pop_eegfiltnew.m:173` `'minphase'           'integer'    [0 1]         0;` |
| `plotfreqz` default | 0 on the command line, 1 in the GUI | `plugins/firfilt/pop_eegfiltnew.m:174` `'plotfreqz'          'integer'    [0 1]         0;` |
| `channels` default | all channels | `plugins/firfilt/pop_eegfiltnew.m:185` `g.channels = [1:EEG.nbchan];` |
| Transition width ratio | 0.25 | `plugins/firfilt/pop_eegfiltnew.m:192` `TRANSWIDTHRATIO = 0.25;` |
| High-pass coding | only locutoff given: becomes an inverted low-pass, `revfilt` = 1 | `plugins/firfilt/pop_eegfiltnew.m:201` `g.revfilt = ~g.revfilt;` |
| Largest transition width | the pass band edge itself for a high-pass | `plugins/firfilt/pop_eegfiltnew.m:217` `maxTBWArray = edgeArray; % Band-/highpass` |
| Heuristic for the transition width | 25% of the edge, at least 2 Hz, at most the edge | `plugins/firfilt/pop_eegfiltnew.m:230` `df = min([max([maxDf * TRANSWIDTHRATIO 2]) maxDf]);` |
| Order from the width | 3.3 divided by the normalized width (Hamming) | `plugins/firfilt/pop_eegfiltnew.m:235` `g.filtorder = 3.3 / (df / EEG.srate); % Hamming window` |
| Even order | rounded up to the next even integer | `plugins/firfilt/pop_eegfiltnew.m:236` `g.filtorder = ceil(g.filtorder / 2) * 2; % Filter order must be even.` |
| Reported width | recomputed from the final order | `plugins/firfilt/pop_eegfiltnew.m:238` `df = 3.3 / g.filtorder * EEG.srate; % Correct reported df in case filter order was adjusted.` |
| Cutoff, minus 6 dB | pass band edge minus half the transition width | `plugins/firfilt/pop_eegfiltnew.m:260` `cutoffArray = edgeArray + dfArray{g.revfilt + 1, length(edgeArray)} / 2;` |
| Window | Hamming, hardcoded, order + 1 points | `plugins/firfilt/pop_eegfiltnew.m:264` `winArray = windows('hamming', g.filtorder + 1);` |
| Hamming definition | 0.54 minus 0.46 cos(2 pi x), symmetric | `plugins/firfilt/windows.m:78` `a = 0.54;` |
| Kernel | windowed sinc, then spectral inversion for the high-pass | `plugins/firfilt/pop_eegfiltnew.m:269` `b = firws(g.filtorder, cutoffArray / fNyquist, filterTypeArray{length(cutoffArray)}, winArray);` |
| Sinc kernel | unity gain at DC before inversion | `plugins/firfilt/firws.m:103` `b = b / sum(b); % Normalization to unity gain at DC` |
| Spectral inversion | sign flip plus 1 at the center tap | `plugins/firfilt/firws.m:108` `b(1, (length(b) - 1) / 2 + 1) = b(1, (length(b) - 1) / 2 + 1) + 1;` |
| Phase | zero phase, non causal, one pass | `plugins/firfilt/pop_eegfiltnew.m:281` `dir = '(zero-phase, non-causal)';` |
| How zero phase is obtained | one pass of the symmetric kernel, output shifted back by the group delay (not a forward and backward pass) | `plugins/firfilt/firfilt.m:62` `groupDelay = (length(b) - 1) / 2;` |
| Filtering function by default | `firfilt` (time domain `filter`, blocks of 1000 frames) | `plugins/firfilt/pop_eegfiltnew.m:300` `EEG = firfilt(EEG, b, [], g.channels);` |
| `minphase` or `usefftfilt` set | `firfiltsplit` instead | `plugins/firfilt/pop_eegfiltnew.m:297` `EEG = firfiltsplit(EEG, b, causal, g.usefftfilt, g.channels);` |
| Edge handling, start | padded with the first sample repeated groupDelay times | `plugins/firfilt/firfilt.m:85` `[temp, zi] = filter(b, 1, double([EEG.data(chaninds, ones(1, groupDelay) * dcArray(iDc)) ...` |
| Edge handling, end | padded with the last sample repeated groupDelay times | `plugins/firfilt/firfilt.m:100` `temp = filter(b, 1, double(EEG.data(chaninds, ones(1, groupDelay) * (dcArray(iDc + 1) - 1))), zi, 2);` |
| Boundary events | each segment between boundary events is filtered on its own | `plugins/firfilt/firfilt.m:69` `dcArray = findboundaries(EEG.event);` |
| Precision | filtering in double | `plugins/firfilt/firfilt.m:93` `filter(b, 1, double(EEG.data(chaninds, blockArray(iBlock):(blockArray(iBlock + 1) - 1))), zi, 2);` |
| Hamming constants in the plugin | normalized width 3.3, pass band deviation 0.0022 (derived: 53.2 dB) | `plugins/firfilt/firwsord.m:59` `winDevArray = [0.089 0.0063 0.0022 0.0002];` |
| Help text of the heuristic | same rule in words | `plugins/firfilt/pop_eegfiltnew.m:39` `%   width is 25% of the lower passband edge, but not lower than 2 Hz, where` |

Arithmetic by hand, `'locutoff', 0.5` only (lines 196 to 261 of `pop_eegfiltnew.m`).

| step | srate = 1024 Hz | srate = 256 Hz |
|---|---|---|
| fNyquist (line 193) | 512 | 128 |
| edgeArray, revfilt (lines 198 to 203) | 0.5, revfilt = 1 | 0.5, revfilt = 1 |
| maxDf (lines 217 to 223) | 0.5 | 0.5 |
| df = min([max([0.5*0.25 2]) 0.5]) (line 230) | min([max([0.125 2]) 0.5]) = min([2 0.5]) = 0.5 Hz | same, 0.5 Hz |
| order = 3.3/(df/srate) (line 235) | 3.3/(0.5/1024) = 3.3*2048 = 6758.4 | 3.3/(0.5/256) = 3.3*512 = 1689.6 |
| even order (line 236) | ceil(6758.4/2)*2 = ceil(3379.2)*2 = 3380*2 = **6760** | ceil(1689.6/2)*2 = ceil(844.8)*2 = 845*2 = **1690** |
| number of points | 6761 | 1691 |
| df = 3.3/order*srate (line 238) | 3.3/6760*1024 = 3379.2/6760 = **0.499881657 Hz** | 3.3/1690*256 = 844.8/1690 = **0.499881657 Hz** |
| cutoff = 0.5 minus df/2 (line 260) | 0.5 minus 0.249940828 = **0.250059172 Hz** (minus 6 dB) | **0.250059172 Hz** |
| transition band | 0.000118343 Hz to 0.5 Hz | 0.000118343 Hz to 0.5 Hz |
| cutoff given to firws (cutoff/fNyquist) | 4.88396820e-4 | 1.95358728e-3 |
| group delay removed (order/2) | 3380 samples = 3.30078 s | 845 samples = 3.30078 s |
| kernel duration | 6761/1024 = 6.6025 s | 1691/256 = 6.6055 s |

The two rates give the same filter in Hz because 6760/1024 = 1690/256 = 6.6015625 s.

## 5. clean_rawdata

### 5a. Every name and value pair of clean_artifacts.m

Names are case sensitive. Either name in the first column is accepted.

| parameter | value at pinned commit | source |
|---|---|---|
| `ChannelCriterion`, `ChannelCorrelationCriterion`, `chancorr_crit` | 0.8 | `plugins/clean_rawdata/clean_artifacts.m:181` `{'chancorr_crit','ChannelCorrelationCriterion','ChannelCriterion'}, 0.8, ...` |
| `LineNoiseCriterion`, `line_crit` | 4 | `plugins/clean_rawdata/clean_artifacts.m:182` `{'line_crit','LineNoiseCriterion'}, 4, ...` |
| `BurstCriterion`, `burst_crit` | 5 | `plugins/clean_rawdata/clean_artifacts.m:183` `{'burst_crit','BurstCriterion'}, 5, ...` |
| `fusechanrej`, `Fusechanrej` | `[]`, unused in clean_artifacts | `plugins/clean_rawdata/clean_artifacts.m:184` `{'fusechanrej','Fusechanrej'}, [], ... % unused in this function` |
| `channels`, `Channels` | `[]` (cell array of labels required) | `plugins/clean_rawdata/clean_artifacts.m:185` `{'channels','Channels'}, [], ...` |
| `channels_ignore`, `Channels_ignore` | `[]` (cell array of labels required) | `plugins/clean_rawdata/clean_artifacts.m:186` `{'channels_ignore','Channels_ignore'}, [], ...` |
| `WindowCriterion`, `window_crit` | 0.25 | `plugins/clean_rawdata/clean_artifacts.m:187` `{'window_crit','WindowCriterion'}, 0.25, ...` |
| `NumSamples`, `num_samples` | 50 | `plugins/clean_rawdata/clean_artifacts.m:188` `{'num_samples','NumSamples'}, 50, ...` |
| `Highpass`, `highpass_band` | [0.25 0.75] (so the filter is applied by default) | `plugins/clean_rawdata/clean_artifacts.m:189` `{'highpass_band','Highpass'}, [0.25 0.75], ...` |
| `ChannelCriterionMaxBadTime`, `channel_crit_maxbad_time` | 0.5 | `plugins/clean_rawdata/clean_artifacts.m:190` `{'channel_crit_maxbad_time','ChannelCriterionMaxBadTime'}, 0.5, ...` |
| `BurstCriterionRefMaxBadChns`, `burst_crit_refmaxbadchns` | 0.075 | `plugins/clean_rawdata/clean_artifacts.m:191` `{'burst_crit_refmaxbadchns','BurstCriterionRefMaxBadChns'}, 0.075, ...` |
| `BurstCriterionRefTolerances`, `burst_crit_reftolerances` | [-inf 5.5] | `plugins/clean_rawdata/clean_artifacts.m:192` `{'burst_crit_reftolerances','BurstCriterionRefTolerances'}, [-inf 5.5], ...` |
| `Distance`, `distance2` | `'euclidian'` | `plugins/clean_rawdata/clean_artifacts.m:193` `{'distance2','Distance'}, 'euclidian', ...` |
| `WindowCriterionTolerances`, `window_crit_tolerances` | [-inf 7] | `plugins/clean_rawdata/clean_artifacts.m:194` `{'window_crit_tolerances','WindowCriterionTolerances'},[-inf 7], ...` |
| `BurstRejection`, `burst_rejection` | `'off'` | `plugins/clean_rawdata/clean_artifacts.m:195` `{'burst_rejection','BurstRejection'},'off', ...` |
| `NoLocsChannelCriterion`, `nolocs_channel_crit` | 0.45 | `plugins/clean_rawdata/clean_artifacts.m:196` `{'nolocs_channel_crit','NoLocsChannelCriterion'}, 0.45, ...` |
| `NoLocsChannelCriterionExcluded`, `nolocs_channel_crit_excluded` | 0.1 | `plugins/clean_rawdata/clean_artifacts.m:197` `{'nolocs_channel_crit_excluded','NoLocsChannelCriterionExcluded'}, 0.1, ...` |
| `MaxMem`, `max_mem` | 64 (MB) | `plugins/clean_rawdata/clean_artifacts.m:198` `{'max_mem','MaxMem'}, 64, ...` |
| `availableRAM_GB` | NaN. If set, it replaces MaxMem | `plugins/clean_rawdata/clean_artifacts.m:203` `max_mem = availableRAM_GB*1000;` |
| `FlatlineCriterion`, `flatline_crit` | 5 (seconds) | `plugins/clean_rawdata/clean_artifacts.m:200` `{'flatline_crit','FlatlineCriterion'}, 5);` |
| Random seed parameter | NOT FOUND (no seed option) | |
| Unknown or misspelled name | no error. It becomes an unused variable and the default stays | `plugins/clean_rawdata/private/hlp_varargin2struct.m:134` `res.(args{k}) = args{k+1}; end` |
| `channels` and `channels_ignore` together | error | `plugins/clean_rawdata/clean_artifacts.m:209` `error('Can include or ignore channel but not both at the same time')` |
| `channels_ignore` effect | those channels are taken out, the rest is cleaned, then they are put back | `plugins/clean_rawdata/clean_artifacts.m:224` `EEG = pop_select(EEG, 'nochannel', channels_ignore);` |
| Sampling rate | rounded for the channel and ASR stages, restored before the window stage | `plugins/clean_rawdata/clean_artifacts.m:246` `EEG.srate = round(EEG.srate);` |

### 5b. pop_clean_rawdata.m against clean_artifacts.m

On the command line, pop_clean_rawdata passes its arguments unchanged, so every option not given takes the clean_artifacts default of 5a (`plugins/clean_rawdata/pop_clean_rawdata.m:176` `options = varargin;` and `:212` `cleanEEG = clean_artifacts(EEG, options{:});`). The GUI always passes the eight main options explicitly.

| parameter | value at pinned commit | source |
|---|---|---|
| Input check | continuous data only | `plugins/clean_rawdata/pop_clean_rawdata.m:41` `error('Input data must be continuous. This data seems epoched.')` |
| GUI `Highpass` | `'off'` (box unchecked, field shows 0.25 0.75). clean_artifacts default: [0.25 0.75] applied | `plugins/clean_rawdata/pop_clean_rawdata.m:129` `opt.Highpass           = 'off';` |
| GUI `FlatlineCriterion` | 5, box checked. Same as clean_artifacts | `plugins/clean_rawdata/pop_clean_rawdata.m:71` `{'style' 'edit' 'string' '5', 'userdata' 'chan' 'tag' 'rmflatsec' 'tooltipstring', wordwrap(` |
| GUI `LineNoiseCriterion` | 4, box checked. Same | `plugins/clean_rawdata/pop_clean_rawdata.m:74` `{'style' 'edit' 'string' '4',  'userdata' 'chan' 'tag' 'rmnoiseval' 'tooltipstring', wordwrap(` |
| GUI `ChannelCriterion` | 0.8, box checked. Same | `plugins/clean_rawdata/pop_clean_rawdata.m:77` `{'style' 'edit' 'string' '0.8', 'userdata' 'chan'  'tag' 'rmcorrval'  'tooltipstring', wordwrap(` |
| GUI `BurstCriterion` | **20**, box checked. clean_artifacts default: **5** | `plugins/clean_rawdata/pop_clean_rawdata.m:81` `{'style' 'edit' 'string' '20', 'tag' 'asrstdval' 'userdata' 'asr' 'tooltipstring', wordwrap(` |
| GUI `Distance` | `'Euclidian'`, Riemannian box unchecked. Same method | `plugins/clean_rawdata/pop_clean_rawdata.m:133` `opt.Distance           = 'Euclidian';` |
| GUI `BurstRejection` | **`'on'`** (box "Remove bad data periods" checked). clean_artifacts default: **`'off'`** | `plugins/clean_rawdata/pop_clean_rawdata.m:163` `opt.BurstRejection = 'on';` |
| GUI `WindowCriterionTolerances` | [-Inf 7], box checked. Same | `plugins/clean_rawdata/pop_clean_rawdata.m:87` `{'style' 'edit' 'string' '-Inf 7','tag', 'rejwinval1', 'userdata' 'rej' 'tooltipstring', wordwrap(` |
| GUI `WindowCriterion` | 25 percent, converted to 0.25. Same | `plugins/clean_rawdata/pop_clean_rawdata.m:160` `opt.WindowCriterion = str2num(outs.rejwinval2)/100;` |
| GUI, unchecked section | passed as `'off'` | `plugins/clean_rawdata/pop_clean_rawdata.m:130` `opt.BurstCriterion     = 'off';` |
| GUI `channels`, `channels_ignore` | not passed unless their box is checked | `plugins/clean_rawdata/pop_clean_rawdata.m:141` `opt.channels_ignore = chanlist;` |
| GUI `fusechanrej` | only shown for several datasets, then checked | `plugins/clean_rawdata/pop_clean_rawdata.m:166` `opt.fusechanrej = outs.commonrej;` |
| Options absent from the GUI | NumSamples, ChannelCriterionMaxBadTime, BurstCriterionRefMaxBadChns, BurstCriterionRefTolerances, NoLocs options, MaxMem, availableRAM_GB: clean_artifacts defaults | `plugins/clean_rawdata/pop_clean_rawdata.m:126` `opt.FlatlineCriterion  = 'off';` (start of the full list of GUI options, lines 126 to 133) |
| Old masks | deleted before the call (single dataset only) | `plugins/clean_rawdata/pop_clean_rawdata.m:204` `EEG.etc = rmfield(EEG.etc, 'clean_channel_mask');` |
| Several datasets | `eeg_eval('clean_artifacts', ...)` then optional `pop_fusechanrej` | `plugins/clean_rawdata/pop_clean_rawdata.m:189` `[ EEG, com ] = eeg_eval( 'clean_artifacts', EEG, 'params', options );` |
| History string | `EEG = pop_clean_rawdata(EEG, ...);` | `plugins/clean_rawdata/pop_clean_rawdata.m:227` `com = sprintf('EEG = pop_clean_rawdata(EEG, %s);', vararg2str(options));` |

### 5c. Fixed constants of each stage

**clean_flatlines** (called as `clean_flatlines(EEG,flatline_crit)`, line 232)

| parameter | value at pinned commit | source |
|---|---|---|
| Maximum flat duration | 5 s (function default, same as passed) | `plugins/clean_rawdata/clean_flatlines.m:42` `max_flatline_duration = 5; end` |
| Maximum jitter | 20 times eps (derived: 4.44e-15) | `plugins/clean_rawdata/clean_flatlines.m:43` `max_allowed_jitter = 20; end` |
| Flat test | absolute first difference below the jitter | `plugins/clean_rawdata/clean_flatlines.m:48` `zero_intervals = reshape(find(diff([false abs(diff(signal.data(c,:)))<(max_allowed_jitter*eps) false])),2,[])';` |
| Removal rule | longest flat run longer than duration times srate | `plugins/clean_rawdata/clean_flatlines.m:49` `if max(zero_intervals(:,2) - zero_intervals(:,1)) > max_flatline_duration*signal.srate` |
| All channels flat | nothing removed | `plugins/clean_rawdata/clean_flatlines.m:55` `disp('Warning: all channels have a flat-line portion; not removing anything.');` |
| Random numbers | none | |

**clean_drifts** (called as `clean_drifts(EEG,highpass_band)`, line 238, only when Highpass is not `'off'`)

| parameter | value at pinned commit | source |
|---|---|---|
| Transition band | [0.25 0.75] Hz from clean_artifacts (function default [0.5 1]) | `plugins/clean_rawdata/clean_drifts.m:39` `transition = [0.5 1]; end` |
| Stop band attenuation | 80 dB | `plugins/clean_rawdata/clean_drifts.m:40` `attenuation = 80; end` |
| Design | Kaiser window, frequency sampling FIR | `plugins/clean_rawdata/clean_drifts.m:46` `B = design_fir(length(wnd)-1,[0 transition 1],[0 0 1 1],[],wnd);` |
| Kaiser beta | 0.1102*(80-8.7) = 7.85726 (derived) | `plugins/clean_rawdata/private/design_kaiser.m:39` `beta = 0.1102*(atten-8.7);` |
| Kaiser length | round(72.05/(2 pi 2.285 (hi-lo)))+1, made odd | `plugins/clean_rawdata/private/design_kaiser.m:43` `N = round((atten-7.95)/(2*pi*2.285*(hi-lo)))+1;` |
| Length at 1024 Hz, derived | hi-lo = 1/1024, round(5138.87)+1 = 5140, made odd: 5141 points (order 5140) | same line |
| Length at 256 Hz, derived | round(1284.72)+1 = 1286, made odd: 1287 points (order 1286) | same line |
| Application | forward and backward (zero phase, response applied twice), per channel, in double | `plugins/clean_rawdata/clean_drifts.m:51` `signal.data(:,c) = filtfilt_fast(B,1,signal.data(:,c)); end` |
| Edge handling | odd reflection of length(B) samples at both ends | `plugins/clean_rawdata/private/filtfilt_fast.m:47` `X = double([bsxfun(@minus,2*X(1,:),X(1+mod(((w+1):-1:2)-1,t),:)); X; bsxfun(@minus,2*X(t,:),X(1+mod(((t-1):-1:(t-w))-1,t),:))]);` |
| Kernel stored | `EEG.etc.clean_drifts_kernel` | `plugins/clean_rawdata/clean_drifts.m:53` `signal.etc.clean_drifts_kernel = B;` |
| Random numbers | none | |

**clean_channels** (called as `clean_channels(EEG,chancorr_crit,line_crit,[],channel_crit_maxbad_time, num_samples)`, line 254)

| parameter | value at pinned commit | source |
|---|---|---|
| Correlation threshold | 0.8 (code default 0.8, help text says 0.85) | `plugins/clean_rawdata/clean_channels.m:62` `corr_threshold = 0.8; end` |
| Line noise threshold | 4 | `plugins/clean_rawdata/clean_channels.m:63` `noise_threshold = 4; end` |
| Window length | 5 s (passed as `[]`), non overlapping | `plugins/clean_rawdata/clean_channels.m:64` `window_len = 5; end` |
| Window start points | 1 : 5*round(srate) : S minus window (last incomplete window dropped) | `plugins/clean_rawdata/clean_channels.m:83` `offsets = 1:window_len:S-window_len;` |
| Maximum bad time | 0.5 from clean_artifacts (function default 0.4) | `plugins/clean_rawdata/clean_channels.m:65` `max_broken_time = 0.4; end` |
| Unit of maximum bad time | a value between 0 and 1 is a fraction of all samples | `plugins/clean_rawdata/clean_channels.m:74` `max_broken_time = size(signal.data,2)*max_broken_time;` |
| RANSAC sample count | 50 | `plugins/clean_rawdata/clean_channels.m:66` `num_samples = 50; end` |
| RANSAC subset fraction | 0.25, not reachable from clean_artifacts | `plugins/clean_rawdata/clean_channels.m:67` `subset_size = 0.25; end` |
| Subset size in channels | round(0.25 times all data channels). Derived: 8 for 30 to 33 channels, 7 for 27 to 29 | `plugins/clean_rawdata/clean_channels.m:70` `subset_size = round(subset_size*size(signal.data,1));` |
| Line noise filter | applied only if srate > 100. FIR of fixed order 100, pass to 45 Hz, stop from 50 Hz, forward and backward | `plugins/clean_rawdata/clean_channels.m:90` `B = design_fir(100,[2*[0 45 50]/signal.srate 1],[1 1 0 0]);` |
| Noise measure | MAD of removed part over MAD of kept part | `plugins/clean_rawdata/clean_channels.m:94` `noisiness = mad(signal.data'-X)./mad(X,1);` |
| Noise z score | robust, across channels, factor 1.4826 | `plugins/clean_rawdata/clean_channels.m:95` `znoise = (noisiness - median(noisiness)) ./ (mad(noisiness,1)*1.4826);` |
| Noise rule | z above the threshold | `plugins/clean_rawdata/clean_channels.m:97` `noise_mask = znoise > noise_threshold;` |
| Locations needed | X, Y, Z for more than half of the channels, else error | `plugins/clean_rawdata/clean_channels.m:104` `error('clean_channels:bad_chanlocs','To use this function most of your channels should have X,Y,Z location measurements.'); end` |
| Channels tested by correlation | all channels with X, Y, Z, whatever their type | `plugins/clean_rawdata/clean_channels.m:108` `usable_channels = find(~cellfun('isempty',x) & ~cellfun('isempty',y) & ~cellfun('isempty',z));` |
| Reconstruction | spherical spline from each random subset to all channels | `plugins/clean_rawdata/clean_channels.m:181` `tmp(subset,:) = real(sphericalSplineInterpolate(locs(:,subset),locs))';` |
| Spline constants | lambda 1e-5, order 4, tolerance eps, at most 500 Legendre terms | `plugins/clean_rawdata/private/sphericalSplineInterpolate.m:27` `if ( nargin < 3 \|\| isempty(lambda) ) lambda=1e-5; end;` |
| Robust estimate | element round(end/2) of the sorted 50 reconstructions (the 25th) | `plugins/clean_rawdata/clean_channels.m:129` `YY = YY(:,:,round(end/2));` |
| Correlation | not centered (no mean removal in the window) | `plugins/clean_rawdata/clean_channels.m:130` `corrs(:,o) = sum(XX.*YY)./(sqrt(sum(XX.^2)).*sqrt(sum(YY.^2)));` |
| Removal rule | flagged windows times window length above the maximum bad time | `plugins/clean_rawdata/clean_channels.m:141` `removed_channels(usable_channels) = sum(flagged,2)*window_len > max_broken_time;` |
| More than 75% removed | error (which triggers the fallback below) | `plugins/clean_rawdata/clean_channels.m:145` `if mean(removed_channels) > 0.75` |
| Random numbers | yes, the random subsets | `plugins/clean_rawdata/clean_channels.m:196` `choice = round((remaining - 1) * rand());  % 0 to remaining-1` |
| Seed | fixed: the global generator is reset on every call (Mersenne Twister, seed 0). `reset_rng` is not an input, it is always true | `plugins/clean_rawdata/clean_channels.m:114` `rng('default')` |
| Cache | the projection matrix is cached in memory for identical arguments | `plugins/clean_rawdata/clean_channels.m:117` `P = hlp_microcache('cleanchans',@calc_projector,locs,num_samples,subset_size);` |

**clean_channels_nolocs** (fallback, called as `clean_channels_nolocs(EEG,nolocs_channel_crit,nolocs_channel_crit_excluded,[],channel_crit_maxbad_time)`, line 258, on any error of clean_channels)

| parameter | value at pinned commit | source |
|---|---|---|
| Fallback trigger | any error in clean_channels, not only missing locations | `plugins/clean_rawdata/clean_artifacts.m:257` `disp('Your dataset appears to lack correct channel locations; using a location-free channel cleaning method.');` |
| Minimum correlation | 0.45 | `plugins/clean_rawdata/clean_channels_nolocs.m:69` `min_corr = 0.45; end` |
| Ignored quantile | 0.1 | `plugins/clean_rawdata/clean_channels_nolocs.m:70` `ignored_quantile = 0.1; end` |
| Window length | 2 s, non overlapping | `plugins/clean_rawdata/clean_channels_nolocs.m:71` `window_len = 2; end` |
| Maximum bad time | 0.5 | `plugins/clean_rawdata/clean_channels_nolocs.m:72` `max_broken_time = 0.5; end` |
| Line noise aware | true: Kaiser FIR, 60 dB, notches at 50 and 60 Hz | `plugins/clean_rawdata/clean_channels_nolocs.m:93` `Bwnd = design_kaiser(2*45/signal.srate,2*50/signal.srate,60,true);` |
| Rule | all retained sorted absolute correlations below the minimum | `plugins/clean_rawdata/clean_channels_nolocs.m:112` `flagged(:,o) = all(sortcc(retained,:) < min_corr);` |
| Random numbers | none | |

**clean_asr** (called as `clean_asr(EEG,burst_crit,[],[],[],burst_crit_refmaxbadchns,burst_crit_reftolerances,[], [], false, max_mem)`, line 271)

| parameter | value at pinned commit | source |
|---|---|---|
| Cutoff | BurstCriterion (function default 5) | `plugins/clean_rawdata/clean_asr.m:128` `cutoff = 5; end` |
| Window length | max(0.5, 1.5*nbchan/srate) s. Derived: 0.5 s for 30 channels at 1024 or 256 Hz | `plugins/clean_rawdata/clean_asr.m:129` `windowlen = max(0.5,1.5*signal.nbchan/signal.srate); end` |
| Step size | floor(srate*windowlen/2) samples. Derived: 256 at 1024 Hz, 64 at 256 Hz | `plugins/clean_rawdata/clean_asr.m:186` `stepsize = floor(signal.srate*windowlen/2); end` |
| Maximum dimensions | 0.66 of the channels. Derived: round(30*0.66) = 20 | `plugins/clean_rawdata/clean_asr.m:131` `maxdims = 0.66; end` |
| Calibration: bad channel fraction | 0.075 from clean_artifacts. Derived: round(30*0.075) = 2 channels | `plugins/clean_rawdata/clean_asr.m:132` `ref_maxbadchannels = 0.075; end` |
| Calibration: tolerances | [-inf 5.5] from clean_artifacts (function default [-3.5 5.5]) | `plugins/clean_rawdata/clean_asr.m:133` `ref_tolerances = [-3.5 5.5]; end` |
| Calibration: window length | 1 s | `plugins/clean_rawdata/clean_asr.m:134` `ref_wndlen = 1; end` |
| Calibration data selection | clean_windows on the same recording | `plugins/clean_rawdata/clean_asr.m:145` `ref_section = clean_windows(signal,ref_maxbadchannels,ref_tolerances,ref_wndlen);` |
| Selection failure | falls back to the whole recording, message only | `plugins/clean_rawdata/clean_asr.m:153` `ref_section = signal;` |
| GPU | false | `plugins/clean_rawdata/clean_asr.m:135` `usegpu = false; end` |
| Memory | 64 MB (function default, same as clean_artifacts) | `plugins/clean_rawdata/clean_asr.m:136` `maxmem = 64; end` |
| Look ahead | windowlen/2. Derived: 0.25 s | `plugins/clean_rawdata/clean_asr.m:194` `[signal.data,state] = asr_process(sig,signal.srate,state,windowlen,windowlen/2,stepsize,maxdims,maxmem,usegpu);` |
| End of recording | mirrored extrapolation of windowlen/2, delay removed afterwards | `plugins/clean_rawdata/clean_asr.m:197` `signal.data(:,1:size(state.carry,2)) = [];` |
| Precision | double | `plugins/clean_rawdata/clean_asr.m:139` `signal.data = double(signal.data);` |

**asr_calibrate** (called as `asr_calibrate(ref_section.data,ref_section.srate,cutoff, [], [], [], [], [], [], [], maxmem)`, clean_asr.m:180)

| parameter | value at pinned commit | source |
|---|---|---|
| Block size | max(10, ceil(C*C*S*8*3*2/(maxmem*2^21))). Depends on MaxMem and on the calibration length. Derived for 30 channels, 10 minutes, MaxMem 64: 198 at 1024 Hz, 50 at 256 Hz | `plugins/clean_rawdata/asr_calibrate.m:123` `blocksize = max(blocksize,ceil((C*C*S*8*3*2)/(maxmem*(2^21))));` |
| Spectral shaping filter | order 8 Yule Walker IIR, used for the statistics only | `plugins/clean_rawdata/asr_calibrate.m:135` `[B,A] = yulewalk(8,freqvals,amps);` |
| Filter frequencies | [0 2 3 13 16 40 min(80,srate/2-1)] Hz and Nyquist | `plugins/clean_rawdata/asr_calibrate.m:129` `freqvals = [[0 2 3 13 16 40 min(80,srate/2-1)]*2/srate 1];` |
| Filter amplitudes | [3 0.75 0.33 0.33 1 1 3 3] | `plugins/clean_rawdata/asr_calibrate.m:130` `amps     = [3 0.75 0.33 0.33 1 1 3 3];` |
| Without yulewalk | stored coefficients for 100, 128, 200, 256, 300, 500, 512 Hz only. 1024 Hz gives an error | `plugins/clean_rawdata/asr_calibrate.m:147` `case 256` |
| Window length | 0.5 s. Derived: N = 512 samples at 1024 Hz, 128 at 256 Hz | `plugins/clean_rawdata/asr_calibrate.m:161` `window_len = 0.5; end` |
| Window overlap | 0.66. Derived step: 174.08 samples at 1024 Hz, 43.52 at 256 Hz, rounded per window | `plugins/clean_rawdata/asr_calibrate.m:163` `window_overlap = 0.66; end` |
| Maximum dropout fraction | 0.1 | `plugins/clean_rawdata/asr_calibrate.m:165` `max_dropout_fraction = 0.1; end` |
| Minimum clean fraction | 0.25 | `plugins/clean_rawdata/asr_calibrate.m:167` `min_clean_fraction = 0.25; end` |
| Covariance | geometric median of block covariances | `plugins/clean_rawdata/asr_calibrate.m:184` `med = block_geometric_median(U/blocksize);` |
| Geometric median | tolerance 1e-5, at most 500 iterations, GPU tried first | `plugins/clean_rawdata/asr_calibrate.m:275` `tol = 1.e-5; end` |
| Mixing matrix | matrix square root of the covariance | `plugins/clean_rawdata/asr_calibrate.m:186` `M = sqrtm(real(reshape(med,C,C)));` |
| Threshold | mean plus cutoff times SD of the component RMS | `plugins/clean_rawdata/asr_calibrate.m:208` `T = diag(mu + cutoff*sig)*V';` |
| Distribution fit: quantiles | [0.022 0.6] | `plugins/clean_rawdata/asr_calibrate.m:355` `quants = [0.022 0.6]; end` |
| Distribution fit: step sizes | [0.01 0.01] | `plugins/clean_rawdata/asr_calibrate.m:357` `step_sizes = [0.01 0.01]; end` |
| Distribution fit: shape range | 1.7:0.15:3.5 | `plugins/clean_rawdata/asr_calibrate.m:359` `beta = 1.7:0.15:3.5; end` |
| Too little calibration data | error | `plugins/clean_rawdata/asr_calibrate.m:191` `error('No enough reference data, call the function from the command line and try changing the ''BurstCriterionRefTolerances'' parameters')` |
| Random numbers | none | |

**asr_process**

| parameter | value at pinned commit | source |
|---|---|---|
| Window in samples | N = round(windowlen*srate). Derived: 512 at 1024 Hz, 128 at 256 Hz | `plugins/clean_rawdata/asr_process.m:119` `N = round(windowlen*srate);` |
| Look ahead in samples | P = round(lookahead*srate). Derived: 256 and 64 | `plugins/clean_rawdata/asr_process.m:120` `P = round(lookahead*srate);` |
| Maximum dimensions | round(C*0.66) | `plugins/clean_rawdata/asr_process.m:114` `maxdims = round(size(data,1)*maxdims); end` |
| Function defaults not used by clean_asr | windowlen 0.5, stepsize 32, maxdims 0.66 | `plugins/clean_rawdata/asr_process.m:101` `stepsize = 32; end` |
| Component rule | keep if variance below threshold, or if among the C minus maxdims smallest | `plugins/clean_rawdata/asr_process.m:172` `keep = D<sum((T*V).^2) \| (1:C)<(C-maxdims);` |
| Reconstruction | pseudo inverse on kept components | `plugins/clean_rawdata/asr_process.m:176` `R = real(M*pinv(bsxfun(@times,keep',V'*M))*V');` |
| Blending | raised cosine between two updates | `plugins/clean_rawdata/asr_process.m:184` `blend = (1-cos(pi*(1:(n-last_n))/(n-last_n)))/2;` |
| Untouched samples | data are rewritten only when the current or the previous matrix is not the identity | `plugins/clean_rawdata/asr_process.m:182` `if ~trivial \|\| ~state.last_trivial` |
| Memory chunks | number of chunks depends on MaxMem, capped at 10000. Derived for 30 channels, 10 minutes, MaxMem 64: 581 chunks at 1024 Hz, 137 at 256 Hz | `plugins/clean_rawdata/asr_process.m:138` `splits = ceil((C*C*S*8*8 + C*C*8*S/stepsize + C*S*8*2 + S*8*5) / (maxmem*1024*1024 - C*C*P*8*3)); % Mysterious. More memory available, less 'splits'` |
| Update points | every stepsize samples inside a chunk, plus the last sample of each chunk | `plugins/clean_rawdata/asr_process.m:156` `update_at = min(stepsize:stepsize:(size(Xcov,2)+stepsize-1),size(Xcov,2));` |
| Low memory message | results may then depend on free memory | `plugins/clean_rawdata/asr_process.m:132` `disp('Memory too low, increasing it (rejection block size now depends on available memory so it might not be 100% reproducible)...');` |
| Random numbers | none in the Euclidean path. The Riemannian path seeds its own generator | `plugins/clean_rawdata/rasr_nonlinear_eigenspace.m:59` `rng(0); % seeds the random number generator to produce a predictable sequence of numbers` |

**clean_windows**: see section 7.

### 5d. Random numbers, summary

| stage | random numbers | seed |
|---|---|---|
| clean_flatlines, clean_drifts, clean_channels_nolocs, clean_asr, asr_calibrate, asr_process, clean_windows | none | not applicable |
| clean_channels | yes (RANSAC subsets) | `rng('default')` at every call, `clean_channels.m:114`. This also resets the global MATLAB generator for whatever runs next |
| asr_calibrate_r, asr_process_r (Riemannian only) | yes | `rng(0)`, `rasr_nonlinear_eigenspace.m:59` |

## 6. BurstRejection, Distance, order of the stages, outputs

| parameter | value at pinned commit | source |
|---|---|---|
| Stage 1 | optional channel subset (`channels`, `channels_ignore`), events set aside | `plugins/clean_rawdata/clean_artifacts.m:226` `EEG.event = []; % will be added back later` |
| Stage 2 | flat channels | `plugins/clean_rawdata/clean_artifacts.m:232` `EEG = clean_flatlines(EEG,flatline_crit);` |
| Stage 3 | high-pass, unless `'off'` | `plugins/clean_rawdata/clean_artifacts.m:238` `EEG = clean_drifts(EEG,highpass_band);` |
| Is the high-pass output returned | yes. The filtered data replace EEG and go through all later stages and into the output | same line, and `plugins/clean_rawdata/clean_artifacts.m:241` `HP = EEG;` |
| `'Highpass','off'` | clean_drifts is skipped. No high-pass is applied anywhere, not even for detection | `plugins/clean_rawdata/clean_artifacts.m:236` `if ~strcmp(highpass_band,'off')` |
| Requirement when off | ASR expects zero mean, high-passed data | `plugins/clean_rawdata/clean_asr.m:23` `%   Signal : continuous data set, assumed to be *zero mean*, e.g., appropriately high-passed (e.g.` |
| Filters used for detection only | 50 Hz low-pass in clean_channels, Yule Walker shaping in ASR | `plugins/clean_rawdata/asr_calibrate.m:42` `%                      when calculating artifact statistics. The output signal does not go through` |
| Stage 4 | bad channels (with the location free fallback) | `plugins/clean_rawdata/clean_artifacts.m:254` `[EEG,removed_channels] = clean_channels(EEG,chancorr_crit,line_crit,[],channel_crit_maxbad_time, num_samples);` |
| Only one channel criterion off | correlation off becomes 0, line noise off becomes 100 | `plugins/clean_rawdata/clean_artifacts.m:252` `line_crit = 100; end` |
| Stage 5 | ASR | `plugins/clean_rawdata/clean_artifacts.m:271` `BUR = clean_asr(EEG,burst_crit,[],[],[],burst_crit_refmaxbadchns,burst_crit_reftolerances,[], [], false, max_mem);` |
| `'Distance'` | chooses the ASR variant. Anything that is not `'euclidian'` (case ignored) runs the Riemannian variant. It is independent of BurstRejection | `plugins/clean_rawdata/clean_artifacts.m:267` `if ~strcmpi(distance2, 'euclidian')` |
| Riemannian call | 10th argument true | `plugins/clean_rawdata/clean_artifacts.m:268` `BUR = clean_asr(EEG,burst_crit,[],[],[],burst_crit_refmaxbadchns,burst_crit_reftolerances,[], [], true, max_mem);` |
| `'BurstRejection','off'` | the ASR output replaces the data (correction) | `plugins/clean_rawdata/clean_artifacts.m:308` `EEG = BUR;` |
| `'BurstRejection','on'`: comparison | a sample is kept when the summed absolute difference across channels between the data before and after ASR is below 1e-8 | `plugins/clean_rawdata/clean_artifacts.m:280` `sample_mask = sum(abs(EEG.data-BUR.data),1) < 1e-8;` |
| `'on'`: tolerance | 1e-8 in data units, fixed | same line |
| `'on'`: kept intervals | runs of kept samples | `plugins/clean_rawdata/clean_artifacts.m:283` `retain_data_intervals = reshape(find(diff([false sample_mask false])),2,[])';` |
| `'on'`: short kept runs | kept runs with end minus start below 5 (5 samples or fewer) are rejected too | `plugins/clean_rawdata/clean_artifacts.m:288` `smallIntervals = diff(retain_data_intervals')' < 5;` |
| `'on'`: minimum length of a rejected run | NOT FOUND (none) | |
| `'on'`: padding around rejected runs | NOT FOUND (none) | |
| `'on'`: removal | kept intervals selected from the data before ASR. Kept samples are not modified by ASR | `plugins/clean_rawdata/clean_artifacts.m:296` `EEG = pop_select(EEG, 'point', retain_data_intervals);` |
| `'on'`: test of the value | exact string `'on'`, case sensitive | `plugins/clean_rawdata/clean_artifacts.m:278` `if strcmp(burst_rejection,'on')` |
| Stage 6 | bad windows, on the output of stage 5 | `plugins/clean_rawdata/clean_artifacts.m:320` `EEG = clean_windows(EEG,window_crit,window_crit_tolerances);` |
| Stage 7 | ignored channels put back, same data portions removed from them | `plugins/clean_rawdata/clean_artifacts.m:344` `oriEEG = eeg_eegrej(oriEEG, ceil(boundloc));` |
| Output `EEG.etc.clean_channel_mask` | logical, true = channel kept, set by clean_flatlines and clean_channels, composed when both remove channels | `plugins/clean_rawdata/clean_channels.m:165` `signal.etc.clean_channel_mask(signal.etc.clean_channel_mask) = ~removed_channels;` |
| Output `EEG.etc.clean_sample_mask`, burst stage | logical over the samples before rejection, true = kept | `plugins/clean_rawdata/clean_artifacts.m:297` `EEG.etc.clean_sample_mask = sample_mask;` |
| Output `EEG.etc.clean_sample_mask`, window stage | composed with the burst mask | `plugins/clean_rawdata/clean_windows.m:159` `signal.etc.clean_sample_mask(oneInds) = sample_mask;` |
| Output `EEG.chaninfo.removedchans` | filled by pop_select for every removed channel | `functions/popfunc/pop_select.m:652` `EEG.chaninfo.removedchans(end+1).(fields{1}) = EEG.chanlocs(iChan).(fields{1});` |
| Output, removed samples | 'boundary' events with a duration, inserted by pop_select through eeg_eegrej | `functions/popfunc/pop_select.m:596` `EEG = eeg_eegrej(EEG, points);` |
| Output `EEG.etc.clean_drifts_kernel` | the high-pass kernel, if the filter ran | `plugins/clean_rawdata/clean_drifts.m:53` `signal.etc.clean_drifts_kernel = B;` |
| Other outputs of clean_artifacts | HP (after high-pass), BUR (before the window stage), removed_channels | `plugins/clean_rawdata/clean_artifacts.m:1` `function [EEG,HP,BUR,removed_channels] = clean_artifacts(EEG,varargin)` |
| Repository documentation of the order | same order | `AGENTS.md:247` contains `Internal processing order: flatlines -> highpass -> bad channels -> ASR bursts -> bad windows.` |

## 7. The final bad-window stage (clean_windows)

Called as `clean_windows(EEG,window_crit,window_crit_tolerances)` (`clean_artifacts.m:320`), skipped if either option is `'off'` (`clean_artifacts.m:318`).

| parameter | value at pinned commit | source |
|---|---|---|
| WindowCriterion | 0.25 from clean_artifacts (function default 0.2) | `plugins/clean_rawdata/clean_windows.m:81` `max_bad_channels = 0.2; end` |
| Conversion to channels | round(channels times fraction). Derived: 8 for 30 to 33 channels, 7 for 27 to 29 | `plugins/clean_rawdata/clean_windows.m:91` `max_bad_channels = round(size(signal.data,1)*max_bad_channels); end` |
| WindowCriterionTolerances | [-inf 7] from clean_artifacts (function default [-3.5 5]) | `plugins/clean_rawdata/clean_windows.m:82` `zthresholds = [-3.5 5]; end` |
| Window length | 1 s. Derived: 1024 or 256 samples | `plugins/clean_rawdata/clean_windows.m:83` `window_len = 1; end` |
| Window overlap | 0.66. Derived step: 348.16 samples at 1024 Hz, 87.04 at 256 Hz, rounded per window | `plugins/clean_rawdata/clean_windows.m:84` `window_overlap = 0.66; end` |
| Window start points | round(1 : N*0.34 : S minus N) | `plugins/clean_rawdata/clean_windows.m:97` `offsets = round(1:N*(1-window_overlap):S-N);` |
| Maximum dropout fraction | 0.1 | `plugins/clean_rawdata/clean_windows.m:85` `max_dropout_fraction = 0.1; end` |
| Minimum clean fraction | 0.25 | `plugins/clean_rawdata/clean_windows.m:86` `min_clean_fraction = 0.25; end` |
| Truncated quantiles | [0.022 0.6] | `plugins/clean_rawdata/clean_windows.m:87` `truncate_quant = [0.022 0.6]; end` |
| Grid step sizes | [0.01 0.01] | `plugins/clean_rawdata/clean_windows.m:88` `step_sizes = [0.01 0.01]; end` |
| Shape range | 1.7:0.15:3.5 | `plugins/clean_rawdata/clean_windows.m:89` `shape_range = 1.7:0.15:3.5; end` |
| Measure | RMS of each channel in each window | `plugins/clean_rawdata/clean_windows.m:104` `X = sqrt(sum(X(bsxfun(@plus,offsets,wnd')))/N);` |
| z score | against a robust fit of the clean RMS distribution of that channel | `plugins/clean_rawdata/clean_windows.m:110` `wz(c,:) = (X - mu)/sig;` |
| Upper rule | window removed when more than max_bad_channels channels have z above 7 | `plugins/clean_rawdata/clean_windows.m:119` `remove_mask(swz(end-max_bad_channels,:) > max(zthresholds)) = true; end` |
| Lower rule | never true with -inf | `plugins/clean_rawdata/clean_windows.m:121` `remove_mask(swz(1+max_bad_channels,:) < min(zthresholds)) = true; end` |
| Removed samples | the whole flagged windows, no padding | `plugins/clean_rawdata/clean_windows.m:125` `removed_samples = repmat(offsets(removed_windows)',1,length(wnd))+repmat(wnd,length(removed_windows),1);` |
| Removal | pop_select on the kept intervals | `plugins/clean_rawdata/clean_windows.m:136` `signal = pop_select(signal, 'point', retain_data_intervals);` |
| Random numbers | none | |
| Recommended value in clean_artifacts help | default 0.25, range 0.05 to 0.3 | `plugins/clean_rawdata/clean_artifacts.m:54` `%                     criterion more aggressive. Default: 0.25. Reasonable range: 0.05 (very` |
| Recommended value in clean_windows help | range 0.05 to 0.3, default 0.2 | `plugins/clean_rawdata/clean_windows.m:15` `%                    contain (more than this and it is removed). Reasonable range is 0.05 (very clean` and `:16` `%                    output) to 0.3 (very lax cleaning of only coarse artifacts). Default: 0.2.` |
| Tolerances in clean_artifacts help | default [-Inf 7] | `plugins/clean_rawdata/clean_artifacts.m:112` `%                               the last stage). Default: [-Inf 7].` |
| A value called "standard" | NOT FOUND. The help gives only a default and a "reasonable range" | |

## 8. Recommended offline settings and changelog notes inside the repository

| parameter | value at pinned commit | source |
|---|---|---|
| tutorial_scripts | NOT FOUND (submodule not checked out, empty folder) | `git submodule status`: `-58bf12dd53e894dd3ee1285946563cd94999db16 tutorial_scripts` |
| BurstCriterion in the code help | 5 aggressive, 20 quite conservative, default 5, GUI 20 | `plugins/clean_rawdata/clean_artifacts.m:47` `%                    and a quite conservative value is 20. Default: 5 (from the GUI, default is 20).` |
| BurstCriterion in the README | 20, "current default value" | `plugins/clean_rawdata/README.md:54` contains `Here, a quite conservative value is 20; this is the current default value.` |
| Rejection instead of correction, README | default for offline processing | `plugins/clean_rawdata/README.md:54` contains `and is the default for offline data processing.` |
| High-pass in the README | 0.25 to 0.75 Hz | `plugins/clean_rawdata/README.md:46` contains `Default is 0.25 to 0.75 Hz.` |
| Flat line, line noise, correlation in the README | 5 s, 4 SD, 0.8 | `plugins/clean_rawdata/README.md:50` contains `The default is a correlation of 0.8.` and `The default is 4 standard deviations.` |
| Channel correlation 0.9 | NOT FOUND anywhere in the clean_rawdata docs or in AGENTS.md | |
| Channel correlation 0.85 | only in the help of clean_channels, which the code contradicts (0.8) | `plugins/clean_rawdata/clean_channels.m:17` `%                          the given time window. Default: 0.85.` |
| Recommended pipeline in the EEGLAB repository | Flatline 5, Channel 0.8, LineNoise 4, Highpass [0.25 0.75], Burst 20, Window 0.25, BurstRejection on, Euclidian, tolerances [-Inf 7] | `AGENTS.md:196` `'BurstCriterion', 20, ...` (block at lines 191 to 200) |
| Same pipeline, position of the reference | average reference before and again after clean_rawdata | `AGENTS.md:203` `EEG = pop_reref(EEG, []);` |
| Parameter table in AGENTS.md | BurstCriterion "20 (GUI)", BurstRejection "'on'" | `AGENTS.md:240` contains `20 (GUI)` and `5=aggressive, 20=conservative` |
| Two pass advice for very noisy data | 40 then 20 | `AGENTS.md:254` contains `'BurstCriterion', 40` |
| Settings in the EEGLAB self test | 5, 0.8, 4, Highpass off, 20, 0.25, BurstRejection on, Euclidian, [-Inf 7] | `functions/supportfiles/test_compiled_version.m:84` starts with `EEG = pop_clean_rawdata(EEG, 'FlatlineCriterion',5,'ChannelCriterion',0.8,'LineNoiseCriterion',4,'Highpass','off','BurstCriterion',20,` |
| Changelog: defaults changed | v1.0, without saying which | `plugins/clean_rawdata/README.md:73` `v1.0 - new default values for some of the rejection tools, new GUI` |
| Changelog: reproducibility | v2.3 | `plugins/clean_rawdata/README.md:81` `v2.3 - add maxmem to asr_calibrate to ensure reproducibility of results` |
| Changelog: high sampling rates | v2.9.1 | `plugins/clean_rawdata/README.md:95` `v2.9.1 - add support for fractional sampling rate; fix too many splits with high sampling frequencies` |
| Changelog: ignored channels | v2.11 | `plugins/clean_rawdata/README.md:99` `v2.11 - Fix issues when ignoring channels (and not removing portions of data); convert more variables to double precision` |
| Changelog: old history note | default values touched in 2013 | `plugins/clean_rawdata/pop_clean_rawdata.m:17` `% 07/16/2013 ver 1.1 by Makoto and Christian. Minor update for help and default values.` |
| Changelog: firfilt transition width | recomputed after rounding the order (2.7), new heuristic (1.5.3), Hamming default (2.0) | `plugins/firfilt/changelog.txt:3` `- BUG: recompute transition band width after ceiling filter order to even integer. Fixes #3.` |
| Changelog: pop_reref | ICA activities recomputed since 2025.1.0 | `functions/popfunc/pop_reref.m:417` contains `As of version 2025.1.0, automatically recalculating ICA component activities` |
| Which exact default changed in which version, with the old value | NOT FOUND (the clones are shallow, one commit each, so `git log` cannot answer) | |

## Uncertain or ambiguous

1. **Version identity.** `eeg_getversion` returns `'dev'`, not a number. The label 2026.0.0-55-g16cc13212 cannot be checked on disk because the clone is shallow and has no tags. Only `eeglab.prj:6` says 2026.0.0. Record the commit hashes, not the version string.
2. **Stale version files.** `CITATION.cff` of clean_rawdata says 2.7 and `changelog.txt` of firfilt stops at 2.7, while the plugin files declare 2.11 and 2.8.
3. **Help text against code.** clean_channels help says correlation default 0.85, code 0.8 (`clean_channels.m:17` and `:62`). sphericalSplineInterpolate help says tolerance 1e-7, code `eps` (`sphericalSplineInterpolate.m:14` and `:30`). AGENTS.md lists BurstRejection default `'on'`, clean_artifacts default is `'off'` (`AGENTS.md:241`, `clean_artifacts.m:195`).
4. **Command line defaults are not the GUI defaults.** A script that calls `pop_clean_rawdata(EEG, 'BurstCriterion', 20)` alone gets Highpass [0.25 0.75] applied and BurstRejection `'off'`. Every option must be written out.
5. **Misspelled option names are silent.** `hlp_varargin2struct` accepts any name (`:134`), so `'burstcriterion'` or `'Burstrejection'` changes nothing and raises nothing. `'BurstRejection'` must be exactly `'on'` (`clean_artifacts.m:278`).
6. **`'Distance'` spelling.** Only `'euclidian'` (any case) selects the standard ASR. The English spelling `'euclidean'` would run the Riemannian variant (`clean_artifacts.m:267`).
7. **Silent skip of ASR.** In the Euclidean branch an error inside clean_asr is caught, printed with `lasterr`, and the function returns (`clean_artifacts.m:272` to `:275`). The output then has no ASR, no window rejection, no restored ignored channels, and no error. Causes read in the code: no `yulewalk` at 1024 Hz (`asr_calibrate.m:156`), too little calibration data (`asr_calibrate.m:191`). Not run, so the exact behavior on the compute server is unverified. A check that `EEG.etc.clean_sample_mask` exists after the call would catch it.
8. **Silent fallback of the channel stage.** Any error of clean_channels, including "more than 75% removed", switches to clean_channels_nolocs with a message only (`clean_artifacts.m:253` to `:262`, the identifier test is commented out).
9. **`channels` and `channels_ignore` lose the masks.** At the end `EEG = oriEEG` (`clean_artifacts.m:357`) replaces the cleaned structure, so `EEG.etc.clean_channel_mask`, `clean_sample_mask` and `clean_drifts_kernel` set on the subset appear to be dropped. Read in the code, not run.
10. **`channels_ignore` and flat channels.** `removed_channels` from clean_channels is a mask over the channels left after clean_flatlines, but it is applied to the channel list from before clean_flatlines (`clean_artifacts.m:327`). If a flat channel was removed, the labels can be shifted, and the flat channel itself is not removed from the final output. Read in the code, not run.
11. **`channels_ignore` and the internal high-pass.** Ignored channels are copied back from the original data, so they are not high-pass filtered when `Highpass` is on (`clean_artifacts.m:354` to `:357`).
12. **`checksamples` does not exist.** `clean_artifacts.m:301` calls `checksamples(EEG)` inside a try with an empty catch. The local function is named `check_rm_samples` (`:366`), and no `checksamples` file is in the repository. The consistency check therefore appears never to run.
13. **Channel types are ignored by three steps.** clean_channels tests every channel that has X, Y, Z (`clean_channels.m:108`). `'interpchan', []` interpolates every entry of removedchans that has a theta (`pop_reref.m:270`). eeg_interp uses every channel with a theta as a source (`eeg_interp.m:224`). If the ERP CORE EOG channels carry coordinates, they would enter all three. Whether they do is not in these sources.
14. **Rank with `'exclude'`.** The loss of exactly one rank derived in section 3 needs all interpolation sources inside the referenced set. With excluded channels that have coordinates, the weights no longer sum to 1 on the referenced set, and the referenced channels could keep full rank numerically. Not run.
15. **Rank is nowhere in the code.** No line of pop_reref.m, reref.m or eeg_interp.m mentions rank. After `'interpchan'`, the kept channels do not sum to zero although one dimension is lost, so a test such as "the channel mean is zero" would fail while the rank is K minus 1.
16. **Results depend on MaxMem.** The block size of asr_calibrate (`:123`) and the number of chunks of asr_process (`:138`, with an update at each chunk end, `:156`) both depend on `MaxMem` or `availableRAM_GB` and on the recording length. Freeze the value. The comment on line 139 of asr_process says the formula is not understood by its maintainers.
17. **GPU in asr_calibrate.** The geometric median tries `gpuArray` first, whatever `usegpu` is (`asr_calibrate.m:254`). On a machine with a GPU and the Parallel Computing Toolbox the numbers may differ in the last digits from a CPU run. Not run.
18. **Global random generator.** clean_channels calls `rng('default')` (`:114`), so any random step that follows in the same MATLAB session (ICA, bootstrap) starts from a reset generator unless it sets its own seed. The state left behind also differs between a cache hit and a cache miss of `hlp_microcache` (`:117`).
19. **Line noise filter is defined in taps.** The FIR of clean_channels has order 100 at any sampling rate (`:90`). At 1024 Hz its frequency resolution is about 10 Hz, so the 45 to 50 Hz edge is much softer than at 256 Hz. The channel stage can therefore give different results at the two rates. The size of the effect is not computed here.
20. **`hlp_diskcache`.** If BCILAB is on the path, clean_asr takes another branch that does not pass `maxmem` (`clean_asr.m:170` to `:175`). The file is not in this repository.
21. **pop_rmbase and boundaries.** After any rejection the mean is removed per segment, not over the whole recording (`pop_rmbase.m:187` to `:196`). The result of the DC step therefore depends on whether it runs before or after clean_rawdata.
22. **Short kept runs in BurstRejection.** The test `< 5` is on end minus start, so runs of exactly 5 samples are rejected too (`clean_artifacts.m:288`). Whether 5 or 4 was intended is not stated.
23. **clean_windows mask message.** If the burst mask and the window mask have inconsistent sizes, the code prints "It is overwritten" but assigns nothing (`clean_windows.m:161`), leaving the old mask.
24. **Not read.** ICLabel and EEG-BIDS were read for their version only. `plugins/dipfit` and `tutorial_scripts` are not on disk.
