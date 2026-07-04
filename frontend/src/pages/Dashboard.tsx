import { useQuery } from '@tanstack/react-query';
import { api } from '../api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Activity, AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { Spinner } from '../components/ui/Spinner';

export default function Dashboard() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ['investigation-stats'],
    queryFn: async () => {
      // For now we will mock this, since there's no direct aggregate stats endpoint for investigations
      // We can fetch incidents and compute.
      const res = await api.get('/incidents');
      const incidents = res.data;
      return {
        active: incidents.filter((i: any) => i.status !== 'resolved').length,
        critical: incidents.filter((i: any) => i.severity === 'critical').length,
        total: incidents.length,
        incidents
      };
    }
  });

  if (isLoading) {
    return <div className="flex h-full items-center justify-center"><Spinner className="w-8 h-8" /></div>;
  }

  const pieData = [
    { name: 'Critical', value: stats?.critical || 0, color: '#ef4444' },
    { name: 'High', value: stats?.incidents.filter((i: any) => i.severity === 'high').length || 0, color: '#eab308' },
    { name: 'Medium', value: stats?.incidents.filter((i: any) => i.severity === 'medium').length || 0, color: '#3b82f6' },
    { name: 'Low', value: stats?.incidents.filter((i: any) => i.severity === 'low').length || 0, color: '#22c55e' },
  ];

  const areaData = [
    { name: 'Mon', investigations: 4 },
    { name: 'Tue', investigations: 3 },
    { name: 'Wed', investigations: 7 },
    { name: 'Thu', investigations: 2 },
    { name: 'Fri', investigations: 6 },
    { name: 'Sat', investigations: 1 },
    { name: 'Sun', investigations: 2 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Overview</h1>
        <p className="text-mutedForeground">Platform-wide metrics and investigation status.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        <Card className="glass">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Active Incidents</CardTitle>
            <Activity className="h-4 w-4 text-mutedForeground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.active}</div>
            <p className="text-xs text-mutedForeground">+2 from last hour</p>
          </CardContent>
        </Card>
        
        <Card className="glass">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Critical Incidents</CardTitle>
            <AlertTriangle className="h-4 w-4 text-destructive" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-destructive">{stats?.critical}</div>
            <p className="text-xs text-mutedForeground">Requires immediate attention</p>
          </CardContent>
        </Card>

        <Card className="glass">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
            <CheckCircle2 className="h-4 w-4 text-success" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-success">94%</div>
            <p className="text-xs text-mutedForeground">Auto-investigations completed</p>
          </CardContent>
        </Card>

        <Card className="glass">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Avg Investigation Time</CardTitle>
            <Clock className="h-4 w-4 text-mutedForeground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">14.2s</div>
            <p className="text-xs text-mutedForeground">-1.5s from last week</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-7">
        <Card className="col-span-4 glass">
          <CardHeader>
            <CardTitle>Investigations Over Time</CardTitle>
            <CardDescription>Number of autonomous investigations triggered in the last 7 days.</CardDescription>
          </CardHeader>
          <CardContent className="pl-2">
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={areaData}>
                  <defs>
                    <linearGradient id="colorInv" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="name" stroke="#a1a1aa" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#a1a1aa" fontSize={12} tickLine={false} axisLine={false} tickFormatter={(value) => `${value}`} />
                  <Tooltip />
                  <Area type="monotone" dataKey="investigations" stroke="#3b82f6" fillOpacity={1} fill="url(#colorInv)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="col-span-3 glass">
          <CardHeader>
            <CardTitle>Incidents by Severity</CardTitle>
            <CardDescription>Distribution of all reported incidents.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex justify-center gap-4 mt-4 text-sm text-mutedForeground">
              {pieData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-1">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: entry.color }} />
                  {entry.name}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
