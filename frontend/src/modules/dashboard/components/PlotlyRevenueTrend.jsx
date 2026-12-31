import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";
import { CURRENCY_SYMBOL } from "../formatters";

// This module holds Plotly.js. RevenueTrendChart loads it lazily, so the main
// bundle and the login/register pages do not download chart code.
const Plot = createPlotlyComponent(Plotly);

const TICK_FORMATS = {
  daily: "%d %b",
  weekly: "%d %b",
  monthly: "%b %Y",
};

export default function PlotlyRevenueTrend({ trend }) {
  return (
    <Plot
      data={[
        {
          type: "scatter",
          mode: "lines+markers",
          x: trend.points.map((point) => point.bucket_start),
          y: trend.points.map((point) => point.revenue),
          name: "Revenue",
          line: { color: "#0f7b63", width: 2.5 },
          marker: { color: "#0f7b63", size: 5 },
          fill: "tozeroy",
          fillcolor: "rgba(15, 123, 99, 0.10)",
          hovertemplate: `%{x|%d %b %Y}<br>Revenue: ${CURRENCY_SYMBOL}%{y:,.2f}<extra></extra>`,
        },
      ]}
      layout={{
        margin: { t: 16, r: 12, b: 44, l: 72 },
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        font: {
          family: "Manrope, ui-sans-serif, system-ui, sans-serif",
          color: "#6b7a75",
          size: 12,
        },
        xaxis: {
          type: "date",
          showgrid: false,
          linecolor: "#e4e0d6",
          tickformat: TICK_FORMATS[trend.granularity],
          automargin: true,
        },
        yaxis: {
          gridcolor: "#ece8de",
          zeroline: false,
          rangemode: "tozero",
          tickprefix: CURRENCY_SYMBOL,
          tickformat: ",.0f",
          automargin: true,
        },
        hovermode: "x",
        showlegend: false,
      }}
      config={{ displayModeBar: false, responsive: true }}
      style={{ width: "100%", height: "320px" }}
      useResizeHandler
    />
  );
}
