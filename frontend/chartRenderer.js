/**
 * IRIUM Chart Renderer (Vanilla JS / Native SVG)
 * Provides high-performance, responsive, interactive chart rendering
 * for Line, Bar, Pie, and Scatter plots in the IRIUM Chat Interface.
 */

(function () {
    const THEME_COLORS = [
        '#10a37f', // Irium Emerald
        '#3b82f6', // Sapphire Blue
        '#f59e0b', // Amber
        '#ec4899', // Pink
        '#8b5cf6', // Violet
        '#06b6d4', // Cyan
        '#10b981', // Mint
        '#6366f1', // Indigo
    ];

    /**
     * Escape HTML string
     */
    function escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = String(text);
        return div.innerHTML;
    }

    /**
     * Render a collection of chart visualizations
     * @param {Array} visualizations - Array of visualization specifications
     * @returns {string} HTML markup for the charts
     */
    function renderVisualizations(visualizations) {
        if (!Array.isArray(visualizations) || visualizations.length === 0) {
            return '';
        }

        let html = '<div class="visualizations-container">';
        visualizations.forEach((vis, idx) => {
            html += renderSingleChart(vis, idx);
        });
        html += '</div>';

        return html;
    }

    /**
     * Render an individual chart card
     */
    function renderSingleChart(vis, chartId) {
        if (!vis || typeof vis !== 'object') {
            return '';
        }

        const type = (vis.type || 'bar').toLowerCase();
        const title = escapeHtml(vis.title || 'Financial Visualization');
        const source = escapeHtml(vis.source || 'IRIUM Financial Research');
        const dateRange = escapeHtml(vis.dateRange || '');
        const data = Array.isArray(vis.data) ? vis.data : [];

        if (data.length === 0) {
            return `
                <div class="chart-card empty-chart">
                    <div class="chart-header">
                        <div class="chart-title-area">
                            <span class="chart-dot"></span>
                            <h4 class="chart-title">${title}</h4>
                        </div>
                    </div>
                    <div class="chart-empty-notice">
                        <p>No verified numerical observations available to display chart.</p>
                    </div>
                </div>
            `;
        }

        const xKey = vis.xKey || 'label';
        const yKey = vis.yKey || 'value';
        const xLabel = escapeHtml(vis.xLabel || xKey);
        const yLabel = escapeHtml(vis.yLabel || yKey);

        let chartSvg = '';
        switch (type) {
            case 'line':
                chartSvg = renderLineChartSvg(data, xKey, yKey, vis.seriesKeys, chartId);
                break;
            case 'pie':
                chartSvg = renderPieChartSvg(data, xKey, yKey, chartId);
                break;
            case 'scatter':
                chartSvg = renderScatterChartSvg(data, xKey, yKey, chartId);
                break;
            case 'bar':
            default:
                chartSvg = renderBarChartSvg(data, xKey, yKey, vis.seriesKeys, chartId);
                break;
        }

        return `
            <div class="chart-card" id="chart-card-${chartId}">
                <div class="chart-header">
                    <div class="chart-title-area">
                        <span class="chart-dot"></span>
                        <div>
                            <h4 class="chart-title">${title}</h4>
                            ${dateRange ? `<span class="chart-period">Period: ${dateRange}</span>` : ''}
                        </div>
                    </div>
                    <div class="chart-badge">
                        <span>${source}</span>
                    </div>
                </div>
                <div class="chart-body">
                    <div class="chart-svg-wrapper">
                        ${chartSvg}
                    </div>
                </div>
                <div class="chart-footer">
                    <div class="chart-axis-info">
                        ${xLabel ? `<span><strong>X:</strong> ${xLabel}</span>` : ''}
                        ${yLabel ? `<span><strong>Y:</strong> ${yLabel}</span>` : ''}
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Render SVG Bar Chart
     */
    function renderBarChartSvg(data, xKey, yKey, seriesKeys, chartId) {
        const width = 640;
        const height = 300;
        const padLeft = 60;
        const padRight = 30;
        const padTop = 30;
        const padBottom = 50;

        const plotWidth = width - padLeft - padRight;
        const plotHeight = height - padTop - padBottom;

        // Extract values
        const values = data.map(d => {
            const v = d[yKey] !== undefined ? d[yKey] : d.value;
            return typeof v === 'number' ? v : parseFloat(v) || 0;
        });

        const maxVal = Math.max(...values, 1) * 1.15;
        const minVal = Math.min(0, Math.min(...values));
        const valRange = maxVal - minVal || 1;

        const barCount = data.length;
        const barSlot = plotWidth / barCount;
        const barWidth = Math.max(12, Math.min(48, barSlot * 0.65));

        // Horizontal Gridlines
        let gridLines = '';
        for (let i = 0; i <= 4; i++) {
            const y = padTop + plotHeight * (1 - i / 4);
            const val = minVal + (valRange * i) / 4;
            const formattedVal = val >= 1000000 ? (val / 1000000).toFixed(1) + 'M' : val >= 1000 ? (val / 1000).toFixed(1) + 'k' : val.toFixed(0);
            gridLines += `
                <line x1="${padLeft}" y1="${y}" x2="${width - padRight}" y2="${y}" stroke="#2d3748" stroke-dasharray="3 3" />
                <text x="${padLeft - 10}" y="${y + 4}" fill="#9ca3af" font-size="11" text-anchor="end">${formattedVal}</text>
            `;
        }

        // Bars & Labels
        let bars = '';
        data.forEach((d, idx) => {
            const rawVal = d[yKey] !== undefined ? d[yKey] : d.value;
            const val = typeof rawVal === 'number' ? rawVal : parseFloat(rawVal) || 0;
            const barH = Math.max(4, (val / maxVal) * plotHeight);
            const x = padLeft + idx * barSlot + (barSlot - barWidth) / 2;
            const y = padTop + plotHeight - barH;
            const label = escapeHtml(String(d[xKey] || d.label || `Item ${idx + 1}`));
            const truncatedLabel = label.length > 14 ? label.slice(0, 12) + '...' : label;
            const color = THEME_COLORS[idx % THEME_COLORS.length];

            bars += `
                <g class="chart-bar-group" data-label="${label}" data-value="${val.toLocaleString()}">
                    <rect x="${x}" y="${y}" width="${barWidth}" height="${barH}" rx="4" fill="${color}" opacity="0.88">
                        <title>${label}: ${val.toLocaleString()}</title>
                    </rect>
                    <text x="${x + barWidth / 2}" y="${y - 6}" fill="#e5e7eb" font-size="11" font-weight="600" text-anchor="middle">
                        ${val >= 100000 ? (val / 1000).toFixed(0) + 'k' : val}
                    </text>
                    <text x="${x + barWidth / 2}" y="${padTop + plotHeight + 18}" fill="#9ca3af" font-size="11" text-anchor="middle">
                        ${truncatedLabel}
                    </text>
                </g>
            `;
        });

        return `
            <svg viewBox="0 0 ${width} ${height}" class="chart-svg" preserveAspectRatio="xMidYMid meet">
                ${gridLines}
                ${bars}
                <line x1="${padLeft}" y1="${padTop + plotHeight}" x2="${width - padRight}" y2="${padTop + plotHeight}" stroke="#4b5563" />
            </svg>
        `;
    }

    /**
     * Render SVG Line Chart
     */
    function renderLineChartSvg(data, xKey, yKey, seriesKeys, chartId) {
        const width = 640;
        const height = 300;
        const padLeft = 60;
        const padRight = 30;
        const padTop = 30;
        const padBottom = 50;

        const plotWidth = width - padLeft - padRight;
        const plotHeight = height - padTop - padBottom;

        const values = data.map(d => {
            const v = d[yKey] !== undefined ? d[yKey] : d.value;
            return typeof v === 'number' ? v : parseFloat(v) || 0;
        });

        const maxVal = Math.max(...values, 1) * 1.12;
        const minVal = Math.max(0, Math.min(...values) * 0.88);
        const valRange = maxVal - minVal || 1;

        // Gridlines
        let gridLines = '';
        for (let i = 0; i <= 4; i++) {
            const y = padTop + plotHeight * (1 - i / 4);
            const val = minVal + (valRange * i) / 4;
            const formattedVal = val >= 1000000 ? (val / 1000000).toFixed(1) + 'M' : val >= 1000 ? (val / 1000).toFixed(1) + 'k' : val.toFixed(0);
            gridLines += `
                <line x1="${padLeft}" y1="${y}" x2="${width - padRight}" y2="${y}" stroke="#2d3748" stroke-dasharray="3 3" />
                <text x="${padLeft - 10}" y="${y + 4}" fill="#9ca3af" font-size="11" text-anchor="end">${formattedVal}</text>
            `;
        }

        // Coordinates
        const points = data.map((d, idx) => {
            const rawVal = d[yKey] !== undefined ? d[yKey] : d.value;
            const val = typeof rawVal === 'number' ? rawVal : parseFloat(rawVal) || 0;
            const x = padLeft + (data.length > 1 ? (idx / (data.length - 1)) * plotWidth : plotWidth / 2);
            const y = padTop + plotHeight - ((val - minVal) / valRange) * plotHeight;
            const label = escapeHtml(String(d[xKey] || d.label || `T${idx + 1}`));
            return { x, y, val, label };
        });

        const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
        const areaPath = `${linePath} L ${points[points.length - 1].x.toFixed(1)} ${padTop + plotHeight} L ${points[0].x.toFixed(1)} ${padTop + plotHeight} Z`;

        // Dots & X-Labels
        let dots = '';
        let xLabels = '';
        points.forEach((p, i) => {
            dots += `
                <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4.5" fill="#10a37f" stroke="#111827" stroke-width="2">
                    <title>${p.label}: ${p.val.toLocaleString()}</title>
                </circle>
            `;
            if (data.length <= 8 || i % Math.ceil(data.length / 6) === 0 || i === data.length - 1) {
                const truncated = p.label.length > 12 ? p.label.slice(0, 10) + '...' : p.label;
                xLabels += `
                    <text x="${p.x.toFixed(1)}" y="${padTop + plotHeight + 20}" fill="#9ca3af" font-size="11" text-anchor="middle">
                        ${truncated}
                    </text>
                `;
            }
        });

        return `
            <svg viewBox="0 0 ${width} ${height}" class="chart-svg" preserveAspectRatio="xMidYMid meet">
                <defs>
                    <linearGradient id="line-grad-${chartId}" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#10a37f" stop-opacity="0.35" />
                        <stop offset="100%" stop-color="#10a37f" stop-opacity="0.0" />
                    </linearGradient>
                </defs>
                ${gridLines}
                <path d="${areaPath}" fill="url(#line-grad-${chartId})" />
                <path d="${linePath}" fill="none" stroke="#10a37f" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
                ${dots}
                ${xLabels}
                <line x1="${padLeft}" y1="${padTop + plotHeight}" x2="${width - padRight}" y2="${padTop + plotHeight}" stroke="#4b5563" />
            </svg>
        `;
    }

    /**
     * Render SVG Pie / Donut Chart
     */
    function renderPieChartSvg(data, xKey, yKey, chartId) {
        const width = 640;
        const height = 300;
        const cx = 200;
        const cy = 150;
        const r = 100;
        const innerR = 50;

        const total = data.reduce((acc, d) => {
            const v = d[yKey] !== undefined ? d[yKey] : d.value;
            return acc + (typeof v === 'number' ? v : parseFloat(v) || 0);
        }, 0) || 1;

        let curAngle = -Math.PI / 2;
        let slices = '';
        let legend = '';

        data.forEach((d, idx) => {
            const rawVal = d[yKey] !== undefined ? d[yKey] : d.value;
            const val = typeof rawVal === 'number' ? rawVal : parseFloat(rawVal) || 0;
            const pct = val / total;
            const sliceAngle = pct * 2 * Math.PI;
            const color = THEME_COLORS[idx % THEME_COLORS.length];
            const label = escapeHtml(String(d[xKey] || d.label || `Item ${idx + 1}`));

            const x1 = cx + r * Math.cos(curAngle);
            const y1 = cy + r * Math.sin(curAngle);
            const x2 = cx + r * Math.cos(curAngle + sliceAngle);
            const y2 = cy + r * Math.sin(curAngle + sliceAngle);

            const ix1 = cx + innerR * Math.cos(curAngle);
            const iy1 = cy + innerR * Math.sin(curAngle);
            const ix2 = cx + innerR * Math.cos(curAngle + sliceAngle);
            const iy2 = cy + innerR * Math.sin(curAngle + sliceAngle);

            const largeArc = sliceAngle > Math.PI ? 1 : 0;

            const pathData = `
                M ${ix1} ${iy1}
                L ${x1} ${y1}
                A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2}
                L ${ix2} ${iy2}
                A ${innerR} ${innerR} 0 ${largeArc} 0 ${ix1} ${iy1}
                Z
            `;

            slices += `
                <path d="${pathData}" fill="${color}" stroke="#111827" stroke-width="2">
                    <title>${label}: ${val.toLocaleString()} (${(pct * 100).toFixed(1)}%)</title>
                </path>
            `;

            // Legend item (arranged in right column)
            const legY = 40 + idx * 26;
            if (legY < height - 10) {
                legend += `
                    <g transform="translate(360, ${legY})">
                        <rect width="12" height="12" rx="3" fill="${color}" />
                        <text x="18" y="10" fill="#e5e7eb" font-size="12" font-weight="500">${label}</text>
                        <text x="230" y="10" fill="#9ca3af" font-size="12" text-anchor="end">${(pct * 100).toFixed(1)}%</text>
                    </g>
                `;
            }

            curAngle += sliceAngle;
        });

        return `
            <svg viewBox="0 0 ${width} ${height}" class="chart-svg" preserveAspectRatio="xMidYMid meet">
                ${slices}
                ${legend}
            </svg>
        `;
    }

    /**
     * Render SVG Scatter Chart
     */
    function renderScatterChartSvg(data, xKey, yKey, chartId) {
        const width = 640;
        const height = 300;
        const padLeft = 60;
        const padRight = 30;
        const padTop = 30;
        const padBottom = 50;

        const plotWidth = width - padLeft - padRight;
        const plotHeight = height - padTop - padBottom;

        const xValues = data.map(d => parseFloat(d[xKey] !== undefined ? d[xKey] : d.x) || 0);
        const yValues = data.map(d => parseFloat(d[yKey] !== undefined ? d[yKey] : d.y) || 0);

        const maxX = Math.max(...xValues, 1) * 1.1;
        const minX = Math.min(...xValues, 0);
        const maxY = Math.max(...yValues, 1) * 1.1;
        const minY = Math.min(...yValues, 0);

        const xRange = maxX - minX || 1;
        const yRange = maxY - minY || 1;

        let dots = '';
        data.forEach((d, idx) => {
            const xVal = parseFloat(d[xKey] !== undefined ? d[xKey] : d.x) || 0;
            const yVal = parseFloat(d[yKey] !== undefined ? d[yKey] : d.y) || 0;
            const cx = padLeft + ((xVal - minX) / xRange) * plotWidth;
            const cy = padTop + plotHeight - ((yVal - minY) / yRange) * plotHeight;
            const label = escapeHtml(String(d.label || d.name || `Point ${idx + 1}`));

            dots += `
                <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5.5" fill="#10a37f" stroke="#ffffff" stroke-width="1.5" opacity="0.85">
                    <title>${label}: (${xVal}, ${yVal})</title>
                </circle>
            `;
        });

        return `
            <svg viewBox="0 0 ${width} ${height}" class="chart-svg" preserveAspectRatio="xMidYMid meet">
                <line x1="${padLeft}" y1="${padTop + plotHeight}" x2="${width - padRight}" y2="${padTop + plotHeight}" stroke="#4b5563" />
                <line x1="${padLeft}" y1="${padTop}" x2="${padLeft}" y2="${padTop + plotHeight}" stroke="#4b5563" />
                ${dots}
            </svg>
        `;
    }

    // Expose globally
    window.renderVisualizations = renderVisualizations;
    window.renderSingleChart = renderSingleChart;
})();
