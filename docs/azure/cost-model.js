/* Planning arithmetic only. No network, storage, telemetry, or document inputs. */
globalThis.AzureCost = {
  estimate(p) {
    const keys = ['pages','inputTokens','outputTokens','inputRate','outputRate','extractionRate',
      'contextRate','retryPercent','platform','pagesPerDocument','reviewPercent','reviewMinutes','reviewerRate'];
    for (const k of keys) {
      if (typeof p[k] !== 'number' || !Number.isFinite(p[k]) || p[k] < 0) throw new Error(`Invalid ${k}`);
    }
    if (p.pagesPerDocument <= 0 || p.reviewPercent > 100 || p.retryPercent > 1000 || p.pages > 1e9) {
      throw new Error('Use a positive pages/document value and valid percentage/volume limits.');
    }
    const attemptPages = p.pages * (1 + p.retryPercent / 100);
    const content = attemptPages * p.extractionRate / 1000;
    const context = attemptPages * p.contextRate / 1000;
    const model = attemptPages * (p.inputTokens * p.inputRate + p.outputTokens * p.outputRate) / 1e6;
    const processing = content + context + model;
    const cloud = processing + p.platform;
    const reviewHours = p.pages / p.pagesPerDocument * p.reviewPercent / 100 * p.reviewMinutes / 60;
    const review = reviewHours * p.reviewerRate;
    const total = cloud + review;
    if (![total, cloud, reviewHours].every(Number.isFinite)) throw new Error('Estimate exceeds numeric limits.');
    return {attemptPages, content, context, model, processing, cloud, reviewHours, review, total,
      perPage: p.pages ? cloud / p.pages : null};
  }
};
