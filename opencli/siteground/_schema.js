const PROVIDER_ID = /^[A-Za-z0-9_-]{8,128}$/;


function number(value) {
  const parsed = Number(String(value ?? '').replaceAll(',', '').trim());
  return Number.isFinite(parsed) ? parsed : null;
}


function percent(used, limit) {
  if (!Number.isFinite(used) || !Number.isFinite(limit) || limit <= 0) return null;
  return Number(((used / limit) * 100).toFixed(3));
}


export function normalizePlanId(value) {
  const normalized = String(value ?? '').trim();
  if (!PROVIDER_ID.test(normalized)) {
    throw new TypeError('An exact non-secret provider plan id is required.');
  }
  return normalized;
}


export function parseStatisticsText(text) {
  const normalized = String(text ?? '').replace(/\s+/g, ' ').trim();
  const web = normalized.match(
    /Web Space\s+([\d,.]+)\s*(GB|MB).*?([\d,.]+)\s*(GB|MB)\s+Used.*?([\d,.]+)\s*(GB|MB)\s+Free/i,
  );
  const inodes = normalized.match(
    /Inodes\s+([\d,]+).*?([\d,]+)\s+Used.*?([\d,]+)\s+Free/i,
  );
  if (!web || !inodes) return [];
  const webLimit = number(web[1]);
  const webUsed = number(web[3]);
  const webFree = number(web[5]);
  const inodeLimit = number(inodes[1]);
  const inodeUsed = number(inodes[2]);
  const inodeFree = number(inodes[3]);
  if ([webLimit, webUsed, webFree, inodeLimit, inodeUsed, inodeFree].some((value) => value === null)) {
    return [];
  }
  const rows = [
    { metric: 'web_space_limit', value: webLimit, unit: web[2].toUpperCase() },
    { metric: 'web_space_used', value: webUsed, unit: web[4].toUpperCase() },
    { metric: 'web_space_free', value: webFree, unit: web[6].toUpperCase() },
    { metric: 'web_space_used_percent', value: percent(webUsed, webLimit), unit: 'percent' },
    { metric: 'inodes_limit', value: inodeLimit, unit: 'count' },
    { metric: 'inodes_used', value: inodeUsed, unit: 'count' },
    { metric: 'inodes_free', value: inodeFree, unit: 'count' },
    { metric: 'inodes_used_percent', value: percent(inodeUsed, inodeLimit), unit: 'percent' },
  ];
  const executionsSection = normalized.match(/Program Executions\s+([\s\S]*?)(?=CPU Seconds|$)/i)?.[1] ?? '';
  const executionsLimitMatch = executionsSection.match(/^([\d,]+)(?:\s*\/\s*hour)?/i);
  if (executionsLimitMatch) {
    const execLimit = number(executionsLimitMatch[1]);
    if (execLimit !== null) {
      rows.push({ metric: 'program_executions_limit', value: execLimit, unit: 'COUNT' });
      const execTail = executionsSection.slice(executionsLimitMatch[0].length);
      const executionsUsedMatch = execTail.match(/(?:^|\s)([\d,]+)\s*(?:Used|peak|\/hr)(?![\w/])/i);
      const execUsed = executionsUsedMatch ? number(executionsUsedMatch[1]) : null;
      if (execUsed !== null) {
        rows.push(
          { metric: 'program_executions_used', value: execUsed, unit: 'COUNT' },
          { metric: 'program_executions_used_percent', value: percent(execUsed, execLimit), unit: 'percent' },
        );
      }
    }
  }
  const cpuLimitMatch = normalized.match(/CPU Seconds\s+([\d,]+)\s*\/\s*hour/i);
  if (cpuLimitMatch) {
    const cpuLimit = number(cpuLimitMatch[1]);
    if (cpuLimit !== null) {
      rows.push({ metric: 'cpu_seconds_limit', value: cpuLimit, unit: 'COUNT' });
    }
  }
  const webSection = normalized.slice(
    (web.index ?? 0) + web[0].length,
    inodes.index ?? normalized.length,
  );
  for (const match of webSection.matchAll(
    /([a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9-]+)*\.[a-z]{2,})\s+\(([\d,.]+)\s*(GB|MB)\)/gi,
  )) {
    const val = number(match[2]);
    if (val !== null) {
      rows.push({
        metric: `site_web_space:${match[1].toLowerCase()}`,
        value: val,
        unit: match[3].toUpperCase(),
      });
    }
  }
  const inodeSectionEnd = normalized.search(/Program Executions|CPU Seconds/i);
  const inodeSection = normalized.slice(
    (inodes.index ?? 0) + inodes[0].length,
    inodeSectionEnd > (inodes.index ?? 0) ? inodeSectionEnd : normalized.length,
  );
  for (const match of inodeSection.matchAll(
    /([a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9-]+)*\.[a-z]{2,})\s+\(([\d,]+)\)/gi,
  )) {
    const val = number(match[2]);
    if (val !== null) {
      rows.push({
        metric: `site_inodes:${match[1].toLowerCase()}`,
        value: val,
        unit: 'count',
      });
    }
  }
  return rows;
}


export function parsePaymentMethodLabels(labels) {
  return labels.flatMap((label) => {
    const match = String(label ?? '').replace(/\s+/g, ' ').trim().match(
      /^Payment method\s+(Primary|Alternative)\s+(card|account)\s+(.+?)\s+ending at(?:\s+\d+)?\s+expires at(?:\s+(\S+))?$/i,
    );
    if (!match) return [];
    return [{
      role: match[1][0].toUpperCase() + match[1].slice(1).toLowerCase(),
      method: match[2].toLowerCase(),
      brand: match[3].trim(),
      expires: match[4] ?? '',
    }];
  });
}
