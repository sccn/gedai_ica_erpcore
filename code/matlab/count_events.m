function counts = count_events(EEG)
% COUNT_EVENTS - number of events per code in a dataset, boundaries left out.
%
% Usage:
%   >> counts = count_events(EEG);
%
% Output:
%   counts - structure array with the fields code (text) and n

types = { EEG.event.type };
types = types(~strcmp(types, 'boundary'));
[codes, ~, index] = unique(types);
counts = struct('code', codes(:), 'n', num2cell(accumarray(index(:), 1)));
