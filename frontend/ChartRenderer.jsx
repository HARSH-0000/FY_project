import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

/**
 * Modern Dark Theme Colors for IRIUM Financial Research Charts
 */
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
 * Custom Dark Theme Tooltip for Financial Charts
 */
const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div
        style={{
          backgroundColor: '#1f2937',
          border: '1px solid #374151',
          borderRadius: '8px',
          padding: '10px 14px',
          boxShadow: '0 4px 12px rgba(0, 0, 0, 0.4)',
          color: '#f3f4f6',
          fontSize: '13px',
          minWidth: '120px',
        }}
      >
        {label && <p style={{ fontWeight: '600', marginBottom: '6px', color: '#9ca3af' }}>{label}</p>}
        {payload.map((entry, index) => (
          <p key={`item-${index}`} style={{ margin: '3px 0', color: entry.color || '#10a37f' }}>
            <span style={{ fontWeight: '500' }}>{entry.name || 'Value'}: </span>
            <span style={{ fontWeight: '700' }}>
              {typeof entry.value === 'number' ? entry.value.toLocaleString() : entry.value}
            </span>
          </p>
        ))}
      </div>
    );
  }
  return null;
};

/**
 * Reusable Chart Renderer for IRIUM Chat Interface
 * Supports Line, Bar, Pie, and Scatter plots
 */
export const ChartRenderer = ({ visualization }) => {
  if (!visualization || typeof visualization !== 'object') {
    return null;
  }

  const {
    type = 'bar',
    title = 'Financial Data Visualization',
    xKey = 'label',
    yKey = 'value',
    seriesKeys,
    xLabel,
    yLabel,
    data = [],
    source,
    dateRange,
  } = visualization;

  if (!Array.isArray(data) || data.length === 0) {
    return (
      <div
        className="chart-empty-state"
        style={{
          padding: '16px',
          background: 'rgba(31, 41, 55, 0.5)',
          borderRadius: '8px',
          border: '1px dashed #374151',
          color: '#9ca3af',
          fontSize: '13px',
          textAlign: 'center',
          marginTop: '12px',
        }}
      >
        <p>No verified numerical observations available to display chart for "{title}".</p>
      </div>
    );
  }

  const renderChart = () => {
    switch (type.toLowerCase()) {
      case 'line':
        return (
          <LineChart data={data} margin={{ top: 15, right: 25, left: 10, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" vertical={false} />
            <XAxis
              dataKey={xKey}
              stroke="#9ca3af"
              fontSize={12}
              tickLine={false}
              label={xLabel ? { value: xLabel, position: 'insideBottom', offset: -15, fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <YAxis
              stroke="#9ca3af"
              fontSize={12}
              tickLine={false}
              label={yLabel ? { value: yLabel, angle: -90, position: 'insideLeft', fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            {seriesKeys && Array.isArray(seriesKeys) && seriesKeys.length > 0 ? (
              seriesKeys.map((key, idx) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  name={key}
                  stroke={THEME_COLORS[idx % THEME_COLORS.length]}
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: THEME_COLORS[idx % THEME_COLORS.length] }}
                  activeDot={{ r: 6 }}
                />
              ))
            ) : (
              <Line
                type="monotone"
                dataKey={yKey}
                name={yLabel || yKey}
                stroke="#10a37f"
                strokeWidth={2.5}
                dot={{ r: 4, fill: '#10a37f' }}
                activeDot={{ r: 6 }}
              />
            )}
          </LineChart>
        );

      case 'pie':
        return (
          <PieChart margin={{ top: 10, right: 10, left: 10, bottom: 10 }}>
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            <Pie
              data={data}
              dataKey={yKey}
              nameKey={xKey}
              cx="50%"
              cy="50%"
              outerRadius={95}
              innerRadius={45}
              paddingAngle={3}
              label={({ percent }) => `${(percent * 100).toFixed(0)}%`}
              labelLine={false}
            >
              {data.map((_, index) => (
                <Cell key={`cell-${index}`} fill={THEME_COLORS[index % THEME_COLORS.length]} stroke="#111827" strokeWidth={2} />
              ))}
            </Pie>
          </PieChart>
        );

      case 'scatter':
        return (
          <ScatterChart margin={{ top: 15, right: 25, left: 10, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
            <XAxis
              dataKey={xKey}
              name={xLabel || xKey}
              stroke="#9ca3af"
              fontSize={12}
              label={xLabel ? { value: xLabel, position: 'insideBottom', offset: -15, fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <YAxis
              dataKey={yKey}
              name={yLabel || yKey}
              stroke="#9ca3af"
              fontSize={12}
              label={yLabel ? { value: yLabel, angle: -90, position: 'insideLeft', fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            <Scatter name={title} data={data} fill="#10a37f" />
          </ScatterChart>
        );

      case 'bar':
      default:
        return (
          <BarChart data={data} margin={{ top: 15, right: 25, left: 10, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" vertical={false} />
            <XAxis
              dataKey={xKey}
              stroke="#9ca3af"
              fontSize={12}
              tickLine={false}
              label={xLabel ? { value: xLabel, position: 'insideBottom', offset: -15, fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <YAxis
              stroke="#9ca3af"
              fontSize={12}
              tickLine={false}
              label={yLabel ? { value: yLabel, angle: -90, position: 'insideLeft', fill: '#9ca3af', fontSize: 12 } : undefined}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            {seriesKeys && Array.isArray(seriesKeys) && seriesKeys.length > 0 ? (
              seriesKeys.map((key, idx) => (
                <Bar
                  key={key}
                  dataKey={key}
                  name={key}
                  fill={THEME_COLORS[idx % THEME_COLORS.length]}
                  radius={[4, 4, 0, 0]}
                />
              ))
            ) : (
              <Bar
                dataKey={yKey}
                name={yLabel || yKey}
                fill="#10a37f"
                radius={[4, 4, 0, 0]}
              >
                {data.map((_, index) => (
                  <Cell key={`bar-cell-${index}`} fill={THEME_COLORS[index % THEME_COLORS.length]} />
                ))}
              </Bar>
            )}
          </BarChart>
        );
    }
  };

  return (
    <div
      className="chart-container"
      style={{
        background: 'linear-gradient(180deg, #182234 0%, #111827 100%)',
        border: '1px solid #2d3748',
        borderRadius: '12px',
        padding: '18px 20px',
        margin: '16px 0',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.35)',
        width: '100%',
        maxWidth: '100%',
        boxSizing: 'border-box',
      }}
    >
      <div
        className="chart-header"
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          marginBottom: '14px',
          borderBottom: '1px solid #2d3748',
          paddingBottom: '10px',
        }}
      >
        <div>
          <h4
            style={{
              margin: '0 0 4px 0',
              fontSize: '15px',
              fontWeight: '700',
              color: '#f9fafb',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <span style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: '#10a37f' }}></span>
            {title}
          </h4>
          {dateRange && (
            <span style={{ fontSize: '11px', color: '#9ca3af', fontWeight: '500' }}>
              Period: {dateRange}
            </span>
          )}
        </div>
        {source && (
          <span
            style={{
              fontSize: '11px',
              color: '#10a37f',
              background: 'rgba(16, 163, 127, 0.12)',
              padding: '3px 8px',
              borderRadius: '6px',
              border: '1px solid rgba(16, 163, 127, 0.3)',
              fontWeight: '600',
            }}
          >
            {source}
          </span>
        )}
      </div>

      <div style={{ width: '100%', height: 320 }}>
        <ResponsiveContainer width="100%" height="100%">
          {renderChart()}
        </ResponsiveContainer>
      </div>
    </div>
  );
};

export default ChartRenderer;
