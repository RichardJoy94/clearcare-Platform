/**
 * Analytics charts component using Recharts.
 */
'use client';

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

interface ChartsProps {
  stats: {
    total_uploads: number;
    total_validations: number;
    pass_rate: number;
    recent_uploads: any[];
  };
}

const COLORS = ['#0ea5e9', '#10b981', '#f59e0b', '#ef4444'];

export default function Charts({ stats }: ChartsProps) {
  // Prepare data for charts
  const statusData = [
    { name: 'Completed', value: stats.recent_uploads.filter(r => r.status === 'completed').length },
    { name: 'Pending', value: stats.recent_uploads.filter(r => r.status === 'pending').length },
    { name: 'Running', value: stats.recent_uploads.filter(r => r.status === 'running').length },
    { name: 'Failed', value: stats.recent_uploads.filter(r => r.status === 'failed').length },
  ].filter(item => item.value > 0);

  const recentTrendsData = stats.recent_uploads
    .slice(0, 10)
    .reverse()
    .map(upload => ({
      name: new Date(upload.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
      uploads: 1,
    }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Status Distribution */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Validation Status Distribution</h3>
        {statusData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={statusData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {statusData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-center text-gray-500 py-12">No data available</p>
        )}
      </div>

      {/* Recent Trends */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Recent Upload Activity</h3>
        {recentTrendsData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={recentTrendsData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="uploads" fill="#0ea5e9" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-center text-gray-500 py-12">No data available</p>
        )}
      </div>
    </div>
  );
}

