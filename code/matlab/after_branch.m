function EEG = after_branch(EEG)
% AFTER_BRANCH - steps applied identically to both arms after the cleaning
% (docs/parameters.md section 7, steps 1 and 2): the removed channels are interpolated
% back from the original 30 channel locations, then the average reference is computed
% over the 30 channels. Both arms end in exactly the same reference, whatever
% reference the cleaning step used inside.
%
% Usage:
%   >> EEG = after_branch(EEG);
%
% Input:
%   EEG - cleaned dataset whose EEG.etc.study.chanlocs30 holds the 30 original locations
%
% Output:
%   EEG - 30 channels in the original order, average reference

chanlocs30 = EEG.etc.study.chanlocs30;
if EEG.nbchan < numel(chanlocs30)
    EEG = pop_interp(EEG, chanlocs30, 'spherical');
end
if ~isequal({ EEG.chanlocs.labels }, { chanlocs30.labels })
    error('after_branch:channels', 'The channels are not the 30 original ones in their order');
end
EEG = pop_reref(EEG, []);
