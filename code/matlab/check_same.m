function check_same(REF, EEG, name)
% CHECK_SAME - stops when a cleaning step did not return the samples, channels and
% events it received.
%
% Usage:
%   >> check_same(INPUT, OUTPUT, 'arm A');

if EEG.pnts ~= REF.pnts || EEG.nbchan ~= REF.nbchan || ~isequal({ EEG.chanlocs.labels }, { REF.chanlocs.labels })
    error('check_same:size', '%s: samples or channels differ from the input', name);
end
if ~isequal({ EEG.event.type }, { REF.event.type }) || ~isequal([ EEG.event.latency ], [ REF.event.latency ])
    error('check_same:events', '%s: events differ from the input', name);
end
