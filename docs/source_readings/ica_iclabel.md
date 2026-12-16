# Arm A source reading: Picard ICA, ICLabel, flagging, removal

Read only. All paths are relative to `temp/sources/`. Each quote is verbatim from the cited line (a pipe inside a quote is written `\|`). Nothing was run in MATLAB.

## 0. Pinned sources as found on disk

| parameter | value at pinned commit | source |
|---|---|---|
| EEGLAB commit | 16cc13212f189403fea4f49f41635027a2327259, clean tree, shallow clone (1 commit), dated 2026-11-25 | `git -C eeglab rev-parse HEAD` |
| EEGLAB version string | 'dev' (no release number in the code) | `eeglab/functions/adminfunc/eeg_getversion.m:44` `vers        = 'dev';` |
| ICLabel commit | 644578bd34c77262ab5563ae4af5fb7269ccc81c, clean tree, dated 2025-11-18 | `git -C eeglab/plugins/ICLabel rev-parse HEAD` |
| ICLabel submodules | matconvnet (092ecb8c04031ddcb1d9a7ba6ebe76a250c4672c) and viewprops (efafbc14e73d196c6d765e6f9dbe76bf4a4f9ed6) are **not checked out** on disk (empty folders) | `git -C eeglab/plugins/ICLabel submodule status` (both lines start with a minus sign) |
| Picard commit | 24a9523d1935edbf65b265ee3e513b0481437e60, clean tree, dated 2026-11-14, subject "MATLAB: add 'extended' option to picard.m; keep the global RNG (#79)" | `git -C picard log -1` |
| Picard version string | 0.8.2. The label "v0.8.2-3" is NOT FOUND in the clone (no git tag, shallow clone) | `picard/picard/__init__.py:19` `__version__ = '0.8.2'` |
| Picard inside EEGLAB | Not a submodule of EEGLAB. It must be installed apart (plugin manager or path). Any folder under `plugins/` is added to the path | `eeglab/AGENTS.md:83` `plugin_askinstall('picard', 'picard', 0);` and `eeglab/eeglab.m:1056` `addpathifnotinlist(fullfile(dircontent(index).folder, dircontent(index).name));` |
| Delorme 2023 template commit | d456aa4e4789546d47ab2e1c8eefcfcff65770fb, dated 2023-07-24 | `git -C eeg_pipelines rev-parse HEAD` |

## 1. Picard (MATLAB)

### 1a. Every option of `picard.m` and its default

| parameter | value at pinned commit | source |
|---|---|---|
| `'m'` (L-BFGS memory) | 7 | `picard/matlab_octave/picard.m:134` `m = 7;` |
| `'maxiter'` | 100 | `picard/matlab_octave/picard.m:135` `maxiter = 100;` |
| `'mode'` | 'ortho' (Picard-O). The other value is 'standard' | `picard/matlab_octave/picard.m:136` `mode = 'ortho';` and `picard/matlab_octave/picard.m:34` `%                             'ortho' (default): runs Picard-O` |
| `'tol'` | 1e-8. Stop when the largest absolute entry of the gradient is below tol | `picard/matlab_octave/picard.m:137` `tol = 1e-8;` and `picard/matlab_octave/picard_standard.m:96` `G_norm = max(max(abs(G)));` |
| `'lambda_min'` | 0.01 | `picard/matlab_octave/picard.m:138` `lambda_min = 0.01;` |
| `'ls_tries'` | 10 | `picard/matlab_octave/picard.m:139` `ls_tries = 10;` |
| `'whiten'` | true | `picard/matlab_octave/picard.m:140` `whiten = true;` |
| `'verbose'` | false in picard.m (pop_runica forces true, see section 2) | `picard/matlab_octave/picard.m:141` `verbose = false;` |
| `'pca'` | No reduction by default. If given, switches to PCA whitening and keeps that many components. Accepted by the parser but absent from the option list of the help text. Never reached through pop_runica (section 2) | `picard/matlab_octave/picard.m:142` `n_components = size(X, 1);` and `picard/matlab_octave/picard.m:176` `whitening_mode = 'pca';` |
| `'centering'` | false. Accepted by the parser but absent from the help text | `picard/matlab_octave/picard.m:143` `centering = false;` |
| whitening type (internal, no option) | 'sph', symmetric sphering `U*diag(1/sqrt(D))*U'` of `R = Y*Y'/T` (no mean removal inside) | `picard/matlab_octave/picard.m:144` `whitening_mode = 'sph';` and `picard/matlab_octave/whitening.m:17` `W = U *  diag(1. ./ sqrt(D)) * U';` |
| `'w_init'` | Empty, which becomes the identity matrix | `picard/matlab_octave/picard.m:145` `w_init = [];` and `picard/matlab_octave/picard.m:220` `w_init = eye(n_components); % Default identity` |
| `'python_defaults'` | false. If true: maxiter 512, tol 1e-7, m 10, centering on, 'logcosh', 'pythonlike', PCA whitening, random w_init | `picard/matlab_octave/picard.m:146` `python_defaults = false;` and `picard/matlab_octave/picard.m:198` `maxiter = 512;` |
| `'distribution'` (density) | 'logistic', score `tanh(Y/2)`. The other value 'logcosh' gives `tanh(Y)`. Only read in mode 'standard' | `picard/matlab_octave/picard.m:147` `distribution = 'logistic';` and `picard/matlab_octave/picard_standard.m:88` `psiY = tanh(Y / 2.);` |
| density in mode 'ortho' | `tanh(Y)`, fixed, with sign switching on the kurtosis sign | `picard/matlab_octave/picardo.m:139` `score = tanh(Y);` and `picard/matlab_octave/picardo.m:79` `signs = sign(K);` |
| `'renormalization'` | 'original' | `picard/matlab_octave/picard.m:148` `renormalization = 'original';` |
| `'extended'` | false. If true the work is done by `picard_python_port` (centred data, PCA whitening, tanh density) | `picard/matlab_octave/picard.m:149` `extended = false;` and `picard/matlab_octave/picard.m:237` `[K, W_algo, Y] = picard_python_port(X, 'ortho', strcmp(mode, 'ortho'), ...` |
| preconditioner (no option) | 2 (Hessian approximation H2), hard coded in the call | `picard/matlab_octave/picard.m:274` `[Y, W_algo] = picard_standard(X_white, m, maxiter, 2, tol, lambda_min, ls_tries, verbose, distribution, renormalization);` |
| fallback line search (no option) | 10 tries, hard coded, after a failed L-BFGS line search | `picard/matlab_octave/picard_standard.m:122` `[tmp, new_Y, new_W, new_loss, direction] = line_search(Y, W, direction, current_loss, 10, false);` |
| unknown option | error | `picard/matlab_octave/picard.m:193` `error(['Parameter ''' param ''' unknown'])` |
| rank check inside picard.m | A warning only, no reduction. Rank is min of `rank(X)` and the count of covariance eigenvalues above 1e-7 | `picard/matlab_octave/picard.m:229` `warning(['Input matrix is of deficient rank. ' ...` and `picard/matlab_octave/picard.m:290` `rankTolerance = 1e-7;` |
| outputs | `[Y, W]` only. `W = W_algo * w_init * W_white` | `picard/matlab_octave/picard.m:1` `function [Y, W] = picard(X, varargin)` and `picard/matlab_octave/picard.m:279` `W = W_algo * w_init * W_white;` |
| random seed option | NOT FOUND. No seed or random_state option exists in picard.m | `picard/matlab_octave/picard.m:160` to `194` (the full `switch param` list) |

### 1b. Which value is "Infomax mode"

| parameter | value at pinned commit | source |
|---|---|---|
| option value for Infomax | **`'mode', 'standard'`** with `'extended'` left at false and `'distribution'` left at 'logistic' | `picard/matlab_octave/picard.m:273` `case 'standard'` |
| help sentence in picard.m | "unconstrained version" versus Picard-O | `picard/matlab_octave/picard.m:30` `% 'mode'                      (string) Chooses to run the orthogonal` and `picard/matlab_octave/picard.m:35` `%                             'standard'       : runs standard Picard` |
| EEGLAB names it Infomax | The GUI preset "Infomax picard.m" is exactly maxiter 500 plus mode standard | `eeglab/functions/popfunc/pop_runica.m:123` `allalgs(end).description = 'Infomax picard.m';` and `eeglab/functions/popfunc/pop_runica.m:124` `allalgs(end).options     = '''maxiter'', 500, ''mode'', ''standard''';` |
| EEGLAB name of the default mode | The preset without mode is named FastICA | `eeglab/functions/popfunc/pop_runica.m:127` `allalgs(end).description = 'FastICA picard.m (fastest)';` and `eeglab/functions/popfunc/pop_runica.m:128` `allalgs(end).options     = '''maxiter'', 500';` |
| README sentence (Python names) | ortho false and extended false is Infomax | `picard/README.rst:38` ``* `ortho=False, extended=False`: same solution as Infomax`` |
| README, the three other cases | extended Infomax, FastICA, Infomax under orthogonal constraint | `picard/README.rst:39` ``* `ortho=False, extended=True`: same solution as extended-Infomax`` and `picard/README.rst:40` ``* `ortho=True, extended=True`: same solution as FastICA`` |
| Python code comment | same statement | `picard/picard/solver.py:135` `# Behaves like Fastica if ortho, standard infomax if not ortho` |
| README_EEGLAB.txt | Says nothing about modes (install note only) | `picard/matlab_octave/README_EEGLAB.txt:1` `To use Picard with EEGLAB, place this folder in the plugin folder of` |
| same likelihood as runica without 'extended' | Yes for the score function: runica logistic uses `1-2*y` with `y = 1/(1+exp(-u))`, which equals `-tanh(u/2)`. Picard standard uses `tanh(Y/2)`. One difference: runica also learns a bias per component by default, Picard has none | `eeglab/functions/sigprocfunc/runica.m:1051` `y=1./(1+exp(-u));` and `eeglab/functions/sigprocfunc/runica.m:1052` `weights = weights + lrate*(BI+(1-2*y)*u')*weights;` and `eeglab/functions/sigprocfunc/runica.m:204` `DEFAULT_BIASFLAG     = 1;         % default to using bias in the ICA update rule` |
| loss minimised in mode 'standard' | `-log(det(W))` plus the mean of `abs(y) + 2*log1p(exp(-abs(y)))` per component | `picard/matlab_octave/picard_standard.m:137` `loss_val = - log(det(W));` and `picard/matlab_octave/picard_standard.m:141` `loss_val = loss_val + mean(abs(y) + 2. * log1p(exp(-abs(y))));` |
| relative gradient in mode 'standard' | `psiY*Y'/T - I`, no orthogonal projection | `picard/matlab_octave/picard_standard.m:93` `G = (psiY * Y') / T - eye(N);` |
| extended Infomax (not arm A as worded) | `'mode','standard','extended',true` | `picard/matlab_octave/picard.m:87` `%                             minimizes the objective of EEGLAB's` |
| limit of the logistic density | It cannot separate sub-Gaussian sources (stated in the test file) | `picard/tests/test_picard_extended.m:2` `% recovered (the logistic density alone cannot separate the sub-Gaussian ones),` |

### 1c. Iteration limit, convergence, randomness

| parameter | value at pinned commit | source |
|---|---|---|
| default maxiter | 100 in picard.m. The value 500 exists only if the caller passes it | `picard/matlab_octave/picard.m:135` `maxiter = 100;` |
| loop and stop rule | `for n_top = 1:maxiter`, break when the gradient norm is below tol | `picard/matlab_octave/picard_standard.m:85` `for n_top = 1:maxiter` and `picard/matlab_octave/picard_standard.m:97` `if G_norm < tol` |
| maxiter reached without convergence | **No warning, no flag, no iteration count returned.** The last W is returned silently. NOT FOUND: any convergence output in picard.m or picard_standard.m | `picard/matlab_octave/picard_standard.m:1` `function [Y, W] = picard_standard(X, m, maxiter, precon, tol, lambda_min, ls_tries, verbose, distribution, renormalization)` |
| only trace of convergence | The verbose line, printed once per completed iteration (the stop test comes before the print). A log that ends at "iteration 500" means the stop test never passed in 500 iterations. A log that ends earlier means it passed at the next iteration | `picard/matlab_octave/picard_standard.m:128` `fprintf('iteration %d, gradient norm = %.6g loss = %.6g\n', n_top, G_norm, current_loss)` |
| line search failure | Message in verbose mode, then a gradient step | `picard/matlab_octave/picard_standard.m:171` `fprintf('line search failed, falling back to gradient.\n');` |
| random initialisation | None by default: identity start, no call to a random generator. Result is deterministic for given data | `picard/matlab_octave/picard.m:220` `w_init = eye(n_components); % Default identity` |
| random start with python_defaults | Random orthogonal start drawn from a local stream with fixed seed 5489. The global generator is untouched | `picard/matlab_octave/picard.m:302` `s = RandStream('mt19937ar', 'Seed', 5489, 'NormalTransform', 'Polar');` |
| fixing a seed | Not needed and not possible by option. A start matrix can be imposed with `'w_init'` | `picard/matlab_octave/picard.m:182` `case 'w_init'` |

### 1d. Python defaults, for comparison only

| parameter | value at pinned commit | source |
|---|---|---|
| Python signature | fun 'tanh', ortho True, extended None, whiten True, centering True, max_iter 500, tol 1e-07, m 7, ls_tries 10, lambda_min 0.01, w_init None, random_state None | `picard/picard/solver.py:16` `def picard(X, fun='tanh', n_components=None, ortho=True, extended=None,` and `picard/picard/solver.py:18` `centering=True, max_iter=500, tol=1e-07, m=7,  ls_tries=10,` |
| Python density | `tanh(alpha*Y)` with alpha 1 (the MATLAB 'logcosh'), not the MATLAB default 'logistic' | `picard/picard/densities.py:38` `self.alpha = 1.` |
| Python start | Random rotation unless w_init is given. Seed through random_state | `picard/picard/solver.py:193` `w_init = np.asarray(random_state.normal(size=(n_components,` |
| Python non convergence | A warning is raised | `picard/picard/solver.py:219` `warnings.warn('Picard did not converge. Final gradient norm : %.4g.'` |
| MATLAB port defaults differ from Python | The port says "matching Python" but uses 512 and m 10 (Python: 500 and 7) | `picard/matlab_octave/picard_python_port.m:40` `opt.max_iter = 512;` and `picard/matlab_octave/picard_python_port.m:42` `opt.m = 10;` |

## 2. How EEGLAB calls Picard and handles rank

| parameter | value at pinned commit | source |
|---|---|---|
| function called | `picard.m` (not `eeg_picard.m`), with verbose true placed first, then the user options | `eeglab/functions/popfunc/pop_runica.m:568` `[~, EEG.icaweights] = picard( tmpdata, 'verbose', true, options2{:});` |
| argument passing | Any key and value not known to pop_runica is forwarded untouched to the algorithm. Both `'maxiter',500` and `'options',{'maxiter',500}` work | `eeglab/functions/popfunc/pop_runica.m:304` `if ~isempty(addoptions), g.options = { g.options{:} addoptions{:}}; end` |
| default maxiter added by pop_runica | **None on the command line.** The 500 is only the text put in the GUI edit box. A command line call without `'maxiter'` runs 100 iterations at most | `eeglab/functions/popfunc/pop_runica.m:124` `allalgs(end).options     = '''maxiter'', 500, ''mode'', ''standard''';` |
| channels used | All channels unless `'chanind'` is given | `eeglab/functions/popfunc/pop_runica.m:441` `g.chanind = 1:EEG.nbchan;` |
| data given to Picard | Double precision, each channel mean removed, epochs concatenated | `eeglab/functions/popfunc/pop_runica.m:480` `tmpdata = double(tmpdata);` and `eeglab/functions/popfunc/pop_runica.m:481` `tmpdata = tmpdata - repmat(mean(tmpdata,2), [1 size(tmpdata,2)]); % zero mean (more precise than single precision)` |
| rank function | Local `getrank` in pop_runica.m: `rank()` of the data and the count of covariance eigenvalues above 1e-7, the smaller of the two | `eeglab/functions/popfunc/pop_runica.m:672` `tmprank = rank(tmpdata);` and `eeglab/functions/popfunc/pop_runica.m:678` `rankTolerance = 1e-7;` and `eeglab/functions/popfunc/pop_runica.m:684` `tmprank2 = min(tmprank, tmprank2);` |
| data used for the rank | First 3000 samples at most | `eeglab/functions/popfunc/pop_runica.m:475` `tmprank = getrank(double(tmpdata(:,1:min(3000, size(tmpdata,2)))), pca_opt);` |
| automatic rank handling for runica | Yes: when rank is below the channel count, `'pca', tmprank` is added by itself | `eeglab/functions/popfunc/pop_runica.m:520` `g.options = [g.options  {'pca' tmprank }]; % automatic for STUDY (batch processing)` |
| automatic rank handling for picard | **None.** `tmprank` is computed but never read in the picard branch (lines 549 to 571). Without `'pca'`, Picard gets the rank deficient data and only warns | `eeglab/functions/popfunc/pop_runica.m:549` `case 'picard'` and `picard/matlab_octave/picard.m:230` `'Please consider to reduce dimensionality (pca) prior to ICA.'])` |
| how `'pca'` is passed | pop_runica finds `'pca'` in the options, runs `runpca` itself, removes `'pca'` from the options, and Picard never sees it | `eeglab/functions/popfunc/pop_runica.m:460` `if strcmpi(g.options{i}, 'pca')` and `eeglab/functions/popfunc/pop_runica.m:566` `options2(pca_ind:pca_ind+1) = [];` |
| positive `'pca', N` | Keep N principal components | `eeglab/functions/popfunc/pop_runica.m:564` `[tmpdata,eigvec] = runpca(tmpdata, g.options{pca_ind+1});` |
| negative `'pca', -k` | Keep (channels minus k) components. No range check in the picard branch (runica itself only accepts -1) | `eeglab/functions/popfunc/pop_runica.m:561` `[tmpdata,eigvec] = runpca(tmpdata, size(tmpdata,1)+g.options{pca_ind+1});` and `eeglab/functions/sigprocfunc/runica.m:291` `if ncomps > chans \|\| ncomps < -1` |
| PCA routine | `runpca`: removes the mean, then `svds` of the transposed data. Returns unit norm components and the mixing matrix | `eeglab/functions/miscfunc/runpca.m:99` `[U,S,V] = svds(data',N);` and `eeglab/functions/miscfunc/runpca.m:102` `pc = U';` and `eeglab/functions/miscfunc/runpca.m:103` `M = (S*V')';` |
| weights after PCA | Picard weights times the pseudo inverse of the PCA mixing matrix, size (N by channels) | `eeglab/functions/popfunc/pop_runica.m:570` `EEG.icaweights = EEG.icaweights*pinv(eigvec);` |
| sphere | Identity (Picard returns one matrix) | `eeglab/functions/popfunc/pop_runica.m:627` `EEG.icasphere  = eye(size(EEG.icaweights,2));` |
| mixing matrix | Pseudo inverse | `eeglab/functions/popfunc/pop_runica.m:630` `EEG.icawinv    = pinv(EEG.icaweights*EEG.icasphere); % a priori same result as inv` |
| component order | Always sorted by decreasing projected variance. The `'reorder'` option is parsed but never read | `eeglab/functions/popfunc/pop_runica.m:637` `windex = windex(end:-1:1); % order large to small` and `eeglab/functions/popfunc/pop_runica.m:300` `'reorder'        'string'  { 'on','off' }   'on';` |
| old ICLabel result | Deleted when ICA is run again | `eeglab/functions/popfunc/pop_runica.m:312` `EEG.etc = rmfield(EEG.etc, 'ic_classification');` |
| rank related flag in eeg_options | NOT FOUND. No option of EEGLAB mentions rank | `eeglab/functions/adminfunc/eeg_optionsbackup.m:16` `% ICA options ` (only two flags follow) |
| `option_computeica` | 1: activations are precomputed and stored in `EEG.icaact` | `eeglab/functions/adminfunc/eeg_optionsbackup.m:17` `option_computeica    = 1 ;  % If set, precompute ICA activations. This requires more RAM but allows faster plotting of component activations. ` |
| `option_scaleicarms` | 1: after ICA, `eeg_checkset` rescales the weights so that activations are in RMS microvolt. Originals kept in `EEG.etc.icaweights_beforerms` | `eeglab/functions/adminfunc/eeg_optionsbackup.m:18` `option_scaleicarms   = 1 ;  % If set, scale ICA component activities to RMS (Root Mean Square) in microvolt (recommended).` and `eeglab/functions/adminfunc/eeg_checkset.m:1013` `EEG.icaweights = EEG.icaweights .* scaling;` |
| `option_single` | 1: data and `icaact` are held in single precision in memory. ICA matrices stay double | `eeglab/functions/adminfunc/eeg_optionsbackup.m:13` `option_single        = 1 ;  % If set, use single precision number (32-bit instead of 64-bit) in memory.` and `eeglab/functions/adminfunc/eeg_checkset.m:777` `if isa(EEG.data, 'double') && option_single` |
| which option file is read | `~/eeg_options.m` of the user if it exists, else the file shipped with EEGLAB. The two shipped files differ on `option_savetwofiles` only among shared flags | `eeglab/functions/adminfunc/eeglab_options.m:63` `option_file = fullfile(homefolder, 'eeg_options.m');` and `eeglab/functions/adminfunc/eeg_options.m:8` `option_savetwofiles = 1 ; % If set, save not one but two files for each dataset (header and data). This allows faster data loading in studies.` |
| average reference matrix | `I - ones/n` over the data channels, no extra channel unless `'refloc'` is given. Rank is n minus 1 | `eeglab/functions/sigprocfunc/reref.m:230` `refmatrix = eye(nchansin)-ones(nchansin)*1/nchansin;` |
| what happens when rank is below the channel count | runica: PCA to the detected rank. picard: nothing unless `'pca'` is passed. No channel is ever removed by pop_runica | `eeglab/functions/popfunc/pop_runica.m:502` `if tmprank == size(tmpdata,1) \|\| pca_opt` |
| **exact call for rank = channels minus 1** | `EEG = pop_runica(EEG, 'icatype', 'picard', 'maxiter', 500, 'mode', 'standard', 'pca', -1);` (same result with `'pca', EEG.nbchan-1`) | `eeglab/functions/popfunc/pop_runica.m:559` `if g.options{pca_ind+1} < 0` and `eeglab/AGENTS.md:304` ``- Average referencing reduces rank by 1: use `'pca', -1` (auto) or `'pca', EEG.nbchan - 1` `` |
| documented example of the same idea (runica) | `'options', {'pca', -1}` after the second average reference | `eeglab/AGENTS.md:207` `EEG = pop_runica(EEG, 'icatype', 'runica', 'options', {'pca', -1});` |
| interpolated channels and rank | NOT FOUND in pop_runica: no test for interpolated channels. With Picard each channel interpolated before ICA lowers the rank by one more and must be counted by hand in `'pca'` | `eeglab/functions/popfunc/pop_runica.m:549` to `571` (no mention of interpolation) |
| EEGLAB advice on interpolation | Interpolate after component removal, not before ICA | `eeglab/functions/popfunc/pop_interp.m:73` `disp('Warning: do not interpolate channels before running ICA');` and `eeglab/AGENTS.md:321` `Interpolate removed or bad channels using spherical spline (default) or other methods. Best done **after ICA component removal** -- interpolating before ICA introduces artificial data that degrades decomposition quality.` |
| EEG.ref after `pop_reref(EEG, [])` | 'average' (through `chanlocs.ref` when channel locations exist, or from 'common') | `eeglab/functions/sigprocfunc/reref.m:242` `g.elocs(ind).ref = 'average';` and `eeglab/functions/adminfunc/eeg_checkset.m:1110` `EEG.ref = EEG.chanlocs(1).ref; ` and `eeglab/functions/popfunc/pop_reref.m:401` `EEG.ref = 'average';` |

## 3. ICLabel

| parameter | value at pinned commit | source |
|---|---|---|
| plugin version string | 'ICLabel1.7' | `eeglab/plugins/ICLabel/eegplugin_iclabel.m:21` `vers = 'ICLabel1.7';` |
| README version history | 1.7 is the last numbered entry, plus one "Pending" line | `eeglab/plugins/ICLabel/README.md:77` `1.7 - minor fixes including updating documentation` |
| classifier default in `iclabel.m` | 'default' when the argument is missing or empty | `eeglab/plugins/ICLabel/iclabel.m:32` `version = 'default';` |
| allowed versions | 'default', 'lite', 'beta' | `eeglab/plugins/ICLabel/iclabel.m:36` `assert(any(strcmp(version, {'default', 'lite', 'beta'})), ...` |
| classifier default in `pop_iclabel.m` | No silent default. Without the argument a dialog opens (first entry "Default (recommended)"). If the dialog fails (no display) the function **returns without labelling** | `eeglab/plugins/ICLabel/pop_iclabel.m:57` `icversion = 0;` and `eeglab/plugins/ICLabel/pop_iclabel.m:62` `varargout = { [] };` |
| network file | `netICL.mat` for 'default' (`_lite`, `_beta` for the others) | `eeglab/plugins/ICLabel/run_ICL.m:26` `netStruct = load(fullfile(pluginpath, ['netICL' version]));` |
| features by version | 'default' adds the autocorrelation feature, 'lite' and 'beta' do not | `eeglab/plugins/ICLabel/iclabel.m:41` `flag_autocorr = true;` |
| class order (7 columns) | Brain, Muscle, Eye, Heart, Line Noise, Channel Noise, Other | `eeglab/plugins/ICLabel/iclabel.m:65` `{'Brain', 'Muscle', 'Eye', 'Heart', ...` and `eeglab/plugins/ICLabel/iclabel.m:66` `'Line Noise', 'Channel Noise', 'Other'};` |
| where results go | `EEG.etc.ic_classification.ICLabel.classifications` (components by 7), `.classes`, `.version` | `eeglab/plugins/ICLabel/iclabel.m:67` `EEG.etc.ic_classification.ICLabel.classifications = labels;` |
| minimum sampling rate | 100 Hz, else error | `eeglab/plugins/ICLabel/iclabel.m:51` `error('ICLabel requires a sampling frequency of at least 100 Hz')` |
| internal re-reference | Yes, on a local copy only: if `EEG.ref` is neither 'average' nor 'averef', the copy is average referenced (ICA matrices included). The returned dataset is not changed | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:15` `if ~isequal(EEG.ref, 'average') && ~isequal(EEG.ref, 'averef')` and `eeglab/plugins/ICLabel/ICL_feature_extractor.m:16` `[~, EEG] = evalc('pop_reref(EEG, [], ''exclude'', setdiff(1:EEG.nbchan, EEG.icachansind));');` |
| channel locations | Required: the scalp map is drawn from `EEG.chanlocs(EEG.icachansind)` and assumed correct | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:14` `% assuming chanlocs are correct` and `eeglab/plugins/ICLabel/ICL_feature_extractor.m:33` `topoplotFast(EEG.icawinv(:, it), EEG.chanlocs(EEG.icachansind), ...` |
| scalp map feature | 32 by 32 grid, NaN set to 0, divided by its largest absolute value | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:29` `topo = zeros(32, 32, 1, ncomp);` and `eeglab/plugins/ICLabel/ICL_feature_extractor.m:41` `topo(:, :, 1, it) = temp_topo / max(abs(temp_topo(:)));` |
| internal resampling of the EEG | None. The spectrum is taken at the native rate up to 100 Hz | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:48` `psd = eeg_rpsd(EEG, 100);` |
| spectrum feature | 1 s Hamming windows, half overlap, median across windows, in dB, 1 to 100 Hz. Padded with the last value if Nyquist is below 100 Hz | `eeglab/plugins/ICLabel/eeg_rpsd.m:16` `n_points = floor(min(EEG.pnts, EEG.srate));` and `eeglab/plugins/ICLabel/eeg_rpsd.m:47` `psdmed(it, :) = 20 * log10(median(temp, 3));` and `eeglab/plugins/ICLabel/ICL_feature_extractor.m:53` `psd = [psd, repmat(psd(:, end), 1, 100 - nfreq)];` |
| notch repair | At 50 and 60 Hz, a bin more than 5 dB below both neighbours is replaced by their mean | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:61` `notch_ind = all(difference > 5, 2);` |
| autocorrelation feature | Continuous data longer than 5 s: Welch estimate on 3 s windows. The autocorrelation function (not the EEG) is resampled to 100 Hz with `resample` (Signal Processing Toolbox) | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:77` `autocorr = eeg_autocorr_welch(EEG);` and `eeglab/plugins/ICLabel/eeg_autocorr_welch.m:10` `n_points = min(EEG.pnts, EEG.srate * 3);` and `eeglab/plugins/ICLabel/eeg_autocorr_welch.m:48` `ac = resample(double(ac'), 100, EEG.srate)';` |
| feature scaling | All features multiplied by 0.99 | `eeglab/plugins/ICLabel/ICL_feature_extractor.m:91` `features = {0.99 * topo, 0.99 * psd, 0.99 * autocorr};` |
| inference | Four copies of each map (sign flip, left right flip, both), probabilities averaged | `eeglab/plugins/ICLabel/run_ICL.m:35` `images = cat(4, images, -images, images(:, end:-1:1, :, :), -images(:, end:-1:1, :, :));` and `eeglab/plugins/ICLabel/run_ICL.m:88` `labels = reshape(mean(reshape(labels', [], 4), 2), 7, [])';` |
| numeric type of the inputs | single | `eeglab/plugins/ICLabel/run_ICL.m:38` `'in_image', single(images), ...` |
| random numbers inside ICLabel | `eeg_rpsd` resets the generator, draws a permutation of **all** windows (100 percent), then takes a median. The output does not depend on the draw | `eeglab/plugins/ICLabel/eeg_rpsd.m:26` `rng('default')` and `eeglab/plugins/ICLabel/eeg_rpsd.m:31` `subset = randperm(n_seg, ceil(n_seg * pct_data / 100)); % need to improve this` and `eeglab/plugins/ICLabel/eeg_rpsd.m:11` `pct_data = 100;` |
| side effect on the global generator | **After every ICLabel call the MATLAB global generator is reseeded from the clock.** Any seed set before `pop_iclabel` is lost | `eeglab/plugins/ICLabel/eeg_rpsd.m:33` `rng('shuffle')` |
| fallback when the MEX files fail | Tries to compile, then runs uncompiled code "about 80x slower" | `eeglab/plugins/ICLabel/run_ICL.m:81` `warning('ICLabel: defaulting to uncompiled matlab code (about 80x slower)')` |
| several datasets with the same ICA | Probabilities are averaged across those datasets (only when `pop_iclabel` gets an array of datasets) | `eeglab/plugins/ICLabel/pop_iclabel.m:89` `icMatrix = icMatrix + EEG(sameICA{iSame}(iDat)).etc.ic_classification.ICLabel.classifications/length(sameICA{iSame});` |

## 4. Flagging and removal

| parameter | value at pinned commit | source |
|---|---|---|
| threshold matrix format | 7 rows by 2 columns, rows in class order (Brain, Muscle, Eye, Heart, Line Noise, Channel Noise, Other), columns [min max] | `eeglab/plugins/ICLabel/pop_icflag.m:8` `%   thresh - [7x2 float] array with threshold values with limits to include` and `eeglab/plugins/ICLabel/pop_icflag.m:47` `cat     = { 'Brain'  'Muscle'  'Eye'  'Heart'  'Line Noise'  'Channel Noise'  'Other' };` |
| comparison operator | **Strict on both sides: min < p < max.** Not >= | `eeglab/plugins/ICLabel/pop_icflag.m:82` `tmpReject  = EEG.etc.ic_classification.ICLabel.classifications(:,iCat) > thresh(iCat,1) & EEG.etc.ic_classification.ICLabel.classifications(:,iCat) < thresh(iCat,2);` |
| combination across classes | Logical OR over the 7 rows | `eeglab/plugins/ICLabel/pop_icflag.m:83` `flagReject = flagReject \| tmpReject;` |
| matrix for Eye or Muscle above 0.9 only | `[NaN NaN; 0.9 1; 0.9 1; NaN NaN; NaN NaN; NaN NaN; NaN NaN]` (row 2 Muscle, row 3 Eye). A NaN row never flags | `eeglab/AGENTS.md:279` `EEG = pop_icflag(EEG, [NaN NaN; 0.9 1; 0.9 1; NaN NaN; NaN NaN; NaN NaN; NaN NaN]);` |
| same matrix as the GUI default | Min 0.9 and max 1 for Muscle and Eye, empty elsewhere (empty becomes NaN) | `eeglab/plugins/ICLabel/pop_icflag.m:48` `defaultMin = { ''       '0.9'     '0.9'  ''       ''            ''               '' };` and `eeglab/plugins/ICLabel/pop_icflag.m:49` `defaultMax = { ''       '1'       '1'    ''       ''            ''               '' };` |
| exact meaning of that matrix | Flags 0.9 < p < 1. A probability equal to exactly 1 is **not** flagged, and p equal to exactly 0.9 is not flagged | same line 82 as above |
| where flags are stored | `EEG.reject.gcompreject` (logical column) | `eeglab/plugins/ICLabel/pop_icflag.m:85` `EEG.reject.gcompreject = flagReject;` |
| components removed by `pop_subcomp(EEG, [], 0)` | Those with `gcompreject == 1` | `eeglab/functions/popfunc/pop_subcomp.m:161` `components = find(EEG.reject.gcompreject == 1);` |
| back projection formula | Data are **replaced** by the projection of the kept components: `icawinv(:,keep) * act(keep,:)`. It is not a subtraction of the removed ones | `eeglab/functions/popfunc/pop_subcomp.m:175` `compproj = EEG.icawinv(:, component_keep)*eeg_getdatact(EEG, 'component', component_keep, 'reshape', '2d');` and `eeglab/functions/popfunc/pop_subcomp.m:208` `EEG.data(EEG.icachansind,:,:) = compproj;` |
| activations used | The stored `EEG.icaact` if present (single precision when `option_single` is 1), else `(icaweights*icasphere)*data` | `eeglab/functions/adminfunc/eeg_getdatact.m:177` `data = EEG.icaact(opt.component,:,:);` and `eeglab/functions/adminfunc/eeg_getdatact.m:196` `data = (EEG.icaweights(opt.component,:)*EEG.icasphere)*data(EEG.icachansind,:);` |
| `EEG.icaweights` after removal | Rows of the removed components deleted. `icasphere` unchanged | `eeglab/functions/popfunc/pop_subcomp.m:213` `EEG.icaweights  = EEG.icaweights(goodinds,:);` |
| `EEG.icawinv` after removal | Columns of the removed components deleted | `eeglab/functions/popfunc/pop_subcomp.m:212` `EEG.icawinv     = EEG.icawinv(:,goodinds);` |
| other fields | `icaact` emptied, `EEG.reject` emptied, ICLabel rows of removed components deleted, set name gets " pruned with ICA" | `eeglab/functions/popfunc/pop_subcomp.m:210` `EEG.icaact  = [];` and `eeglab/functions/popfunc/pop_subcomp.m:216` `EEG.reject      = [];` and `eeglab/functions/popfunc/pop_subcomp.m:222` `EEG.etc.ic_classification.ICLabel.classifications = EEG.etc.ic_classification.ICLabel.classifications(goodinds,:);` |
| `keepcomp` (4th argument) | Default 0. If 1, the listed components are the ones kept (only when a list is given) | `eeglab/functions/popfunc/pop_subcomp.m:81` `keepflag = 0;` and `eeglab/functions/popfunc/pop_subcomp.m:167` `if keepflag == 1; components  = setdiff_bc([1:size(EEG.icaweights,1)], components); end` |
| `plotag` (3rd argument) | Default 0. Any other value opens a confirmation dialog | `eeglab/functions/popfunc/pop_subcomp.m:78` `plotag = 0;` |
| zero component flagged | The function still runs and replaces the data by the projection of all components (message "removing 0 components"). It returns early only when `gcompreject` is empty | `eeglab/functions/popfunc/pop_subcomp.m:173` `fprintf('Computing projection and removing %d components ....\n', length(components));` and `eeglab/functions/popfunc/pop_subcomp.m:163` `fprintf('Warning: no components specified, no rejection performed\n');` |
| the other removal path in EEGLAB (not used by pop_subcomp) | Subtraction of the removed components, used by `eeg_getdatact(...,'rmcomps')` | `eeglab/functions/adminfunc/eeg_getdatact.m:284` `data(rmchan,:) = data(rmchan,:) - EEG.icawinv(rmchanica,opt.rmcomps)*rmcomps(:,:);` |

## 5. What the Delorme 2023 template script used

File `eeg_pipelines/eeglab/process_eeglab_template.m`, in order.

| parameter | value at pinned commit | source |
|---|---|---|
| paper and software | "EEG is better left alone", tested with EEGLAB 2023.0, Picard plugin required (its version is NOT FOUND) | `eeg_pipelines/eeglab/process_eeglab_template.m:10` `% Tested successfuly with EEGLAB 2023.0` and `eeg_pipelines/eeglab/process_eeglab_template.m:9` `% Requires to have EEGLAB installed and to install the Picard plugin` |
| step 1, high pass | 0.5 Hz, `pop_eegfiltnew` defaults | `eeg_pipelines/eeglab/process_eeglab_template.m:33` `EEG = pop_eegfiltnew(EEG, 'locutoff',0.5);` |
| step 2, drop non EEG channels | by label | `eeg_pipelines/eeglab/process_eeglab_template.m:34` `EEG = pop_select( EEG, 'nochannel',removeChans); % list here channels to ignore` |
| step 3, bad channels and bad data | clean_rawdata: Flatline 4, Channel 0.85, LineNoise 4, Highpass off, Burst 20 with rejection on, Window 0.25, Euclidian, tolerances [-Inf 7] | `eeg_pipelines/eeglab/process_eeglab_template.m:38` `EEG = pop_clean_rawdata(EEG, 'FlatlineCriterion',4,'ChannelCriterion',0.85,'LineNoiseCriterion',4,'Highpass','off',...` and `eeg_pipelines/eeglab/process_eeglab_template.m:39` `'BurstCriterion',20,'WindowCriterion',0.25,'BurstRejection','on','Distance','Euclidian','WindowCriterionTolerances',[-Inf 7] );` |
| step 4, ICA | **Picard, maxiter 500, no `'mode'`, no `'pca'`.** With picard.m at the pinned commit this is mode 'ortho' (Picard-O, the "FastICA" preset of EEGLAB), not Infomax. The comment only says how to get Infomax | `eeg_pipelines/eeglab/process_eeglab_template.m:42` `EEG = pop_runica(EEG, 'icatype', 'picard', 'maxiter', 500); % Use mode standard for Infomax` |
| step 5, ICLabel | 'default' | `eeg_pipelines/eeglab/process_eeglab_template.m:43` `EEG = pop_iclabel(EEG, 'default');` |
| step 6, flag | Muscle in (0.9, 1) or Eye in (0.9, 1), other classes off | `eeg_pipelines/eeglab/process_eeglab_template.m:44` `EEG = pop_icflag(EEG, [NaN NaN;0.9 1;0.9 1;NaN NaN;NaN NaN;NaN NaN;NaN NaN]);` |
| step 7, remove | flagged components, no dialog | `eeg_pipelines/eeglab/process_eeglab_template.m:45` `EEG = pop_subcomp( EEG, [], 0);` |
| step 8, interpolate removed channels | after component removal, default method (spherical) | `eeg_pipelines/eeglab/process_eeglab_template.m:48` `EEG = pop_interp(EEG, chanlocs);` and `eeglab/functions/popfunc/pop_interp.m:67` `method = 'spherical';` |
| step 9, epochs | -0.3 to 0.7 s | `eeg_pipelines/eeglab/process_eeglab_template.m:52` `EEGcond1 = pop_epoch( EEG, {  conditions{1} }, [-0.3 0.7], 'newname', 'Cond1', 'epochinfo', 'yes');` |
| average reference before ICA | NOT FOUND. The script contains no `pop_reref` call | whole file (63 lines) |
| baseline removal | NOT FOUND in the script | whole file (63 lines) |
| other ICA or ICLabel code of the paper | NOT FOUND. This template is the only EEGLAB script in the repository | `git -C eeg_pipelines ls-files` |

## Uncertain or ambiguous

1. **Arm A is not what the Delorme 2023 template ran.** The template passes no `'mode'`, so with the pinned picard.m it ran Picard-O (`mode = 'ortho'`), which EEGLAB itself labels "FastICA picard.m (fastest)". The comment on that line only points to mode standard for Infomax. The default of the Picard release used in 2022 and 2023 cannot be checked here (shallow clone, one commit). The paper text was not part of my sources. Decide and record whether arm A follows the paper's words or the template's code.
2. **"Infomax" can mean two things.** `'mode','standard'` alone is plain (logistic) Infomax, which the Picard test file says cannot separate sub-Gaussian sources (line noise is the usual example, my addition). EEGLAB's own default for runica is extended Infomax (`eeglab/functions/popfunc/pop_runica.m:113` `allalgs(1).options     = '''extended'', 1';`). Picard offers it with `'extended', true`, which also changes centring, whitening (PCA) and the density (tanh). Arm A should say "extended false" in so many words. Also, the README sentence "same solution as Infomax" is written for the Python code, whose density is `tanh(Y)`. The MATLAB default density is the logistic one, `tanh(Y/2)`, which is the one runica uses. A Python cross check would therefore not give identical weights.
3. **Rank is not handled for Picard.** Without `'pca'` the average referenced data reach Picard with rank n minus 1, picard.m only warns, and the sphering divides by the square root of a near zero eigenvalue (`picard/matlab_octave/whitening.m:17`). The size of the damage was not measured (nothing was run). `'pca', -1` must be in the frozen call, and it is correct only if no channel was interpolated before ICA.
4. **No convergence report.** With tol 1e-8 and 500 iterations there is no warning if Picard stops on the iteration cap. The only evidence is the verbose log (last line "iteration 500"). Suggest saving the log and recording, per recording, the number of iterations and the last gradient norm. Whether tol stays at 1e-8 (MATLAB default) or 1e-7 (Python default) is a choice to freeze.
5. **`svds` inside `runpca`.** It is a MATLAB built in, not in the sources. Whether it uses a random start vector, and whether its result is identical across runs and MATLAB releases, is NOT FOUND here. To check in the pilot by running the ICA twice and comparing the weights.
6. **The 1e-7 rank tolerance in picard.m is absolute.** After `runpca` the components have unit norm, so their covariance eigenvalues equal 1 over the number of samples (my derivation from `eeglab/functions/miscfunc/runpca.m:102`, not a quote). Above 10 million samples the rank test would print a false warning. No effect on the result, and ERP CORE recordings are far shorter.
7. **`>= 0.90` versus the code.** `pop_icflag` tests `> 0.9` and `< 1`. The two differ for p exactly 0.9 (harmless) and for p exactly 1 (a perfect Eye or Muscle score would be kept in the data). Whether ICLabel ever outputs exactly 1 in single precision is NOT FOUND in the sources. To check in the pilot (count of values equal to 1). If exact `>=` is wanted, set `EEG.reject.gcompreject` directly from columns 2 and 3 instead of calling `pop_icflag`, and record it as a deviation from the published call.
8. **Help text of `pop_icflag` disagrees with itself.** It says "The 6 categories" and lists 7 (`eeglab/plugins/ICLabel/pop_icflag.m:9`), and its example uses `0 0` rows where AGENTS.md and the template use `NaN NaN`. Both never flag, given the strict test.
9. **ICLabel reseeds the global random generator from the clock** (`eeglab/plugins/ICLabel/eeg_rpsd.m:33`). ICLabel's own output is not affected, but any MATLAB step after it that draws random numbers must set its seed after the call.
10. **matconvnet is missing from the checkout.** The ICLabel submodules are empty on disk, so the network code (and `uncompiled_network_evaluation`, called at `eeglab/plugins/ICLabel/run_ICL.m:82` and defined nowhere in the files present) could not be read. Whether the MEX path and the uncompiled path give identical probabilities on the Linux machine is NOT FOUND. The pilot should log which path ran.
11. **`pop_iclabel` without the version argument** opens a dialog and, with no display, returns without labelling and without error. Always pass `'default'`.
12. **EEGLAB options come from `~/eeg_options.m` if that file exists** on the compute machine, not from the pinned repository. `option_single`, `option_computeica` and `option_scaleicarms` should be printed and saved with each run.
13. **Single precision in the back projection.** With `option_single = 1` the stored activations are single, so `pop_subcomp` rebuilds the data from single precision activations. Both arms should end in the same numeric type.
14. **Zero flagged components.** `pop_subcomp` still replaces the data by the projection of all components. With `'pca', -1` on average referenced data this is the identity up to rounding (my inference, not run).
15. **`'original'` Hessian regularisation in picard_standard.m** indexes `a(i_pb, j_pb)` with two index vectors (`picard/matlab_octave/picard_standard.m:243`), while the 'pythonlike' branch uses `sub2ind` (`picard/matlab_octave/picard_standard.m:209`). The two do not touch the same entries. This acts on the preconditioner only (the path to the solution), not on the gradient or the loss.
16. **Loss without absolute value.** `picard/matlab_octave/picard_standard.m:137` uses `log(det(W))`, the Python code uses `slogdet` (`picard/picard/_core_picard.py:181`). Behaviour if `det(W)` turns negative during a line search was not examined.
17. **Boundaries in ICLabel features.** `eeg_rpsd` and `eeg_autocorr_welch` cut continuous data into fixed windows with no test for boundary events. NOT FOUND: any handling of the gaps left by clean_rawdata.
18. **"v0.8.2-3"** could not be confirmed: the code says 0.8.2 and the clone has no tag.

## Sources and credibility

| source | what it supports | credibility (0 to 10) |
|---|---|---|
| EEGLAB code at 16cc132 | what pop_runica, pop_subcomp, eeg_checkset do | 10 for behaviour of the code, read directly |
| ICLabel code at 644578b | classifier defaults, features, flagging | 10 for the files present, network code not read (submodule missing) |
| Picard code at 24a9523 | options, defaults, stop rule | 10 for behaviour of the code |
| Picard README.rst | mapping of modes to Infomax and FastICA | 7, authors' documentation, written for the Python names |
| EEGLAB AGENTS.md | recommended calls ('pca', -1, flag matrix) | 6, guidance file, not peer reviewed, partly about runica |
| eeg_pipelines template at d456aa4 | what the published pipeline called | 8 as the public code of a peer reviewed paper (Delorme 2023, Sci Rep), but the paper text itself was not read here |
