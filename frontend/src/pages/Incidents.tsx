import { useQuery } from '@tanstack/react-query';
import { api } from '../api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Spinner } from '../components/ui/Spinner';
import { Plus, Search, FileSearch } from 'lucide-react';
import { Link } from 'react-router-dom';
import { format } from 'date-fns';

export default function Incidents() {
  const { data: incidents, isLoading } = useQuery({
    queryKey: ['incidents'],
    queryFn: async () => {
      const res = await api.get('/incidents');
      return res.data;
    }
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Incidents</h1>
          <p className="text-mutedForeground">Manage and investigate production incidents.</p>
        </div>
        <Button className="gap-2">
          <Plus className="w-4 h-4" />
          Report Incident
        </Button>
      </div>

      <Card className="glass">
        <CardHeader className="py-4">
          <div className="flex items-center gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-mutedForeground" />
              <input
                type="text"
                placeholder="Search incidents..."
                className="w-full bg-background border border-border rounded-md pl-10 pr-4 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50"
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex h-32 items-center justify-center">
              <Spinner className="w-8 h-8" />
            </div>
          ) : (
            <div className="relative w-full overflow-auto">
              <table className="w-full caption-bottom text-sm">
                <thead className="[&_tr]:border-b [&_tr]:border-border">
                  <tr className="border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted">
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">ID</th>
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">Title</th>
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">Service</th>
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">Severity</th>
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">Status</th>
                    <th className="h-12 px-4 text-left align-middle font-medium text-mutedForeground">Reported At</th>
                    <th className="h-12 px-4 text-right align-middle font-medium text-mutedForeground">Actions</th>
                  </tr>
                </thead>
                <tbody className="[&_tr:last-child]:border-0">
                  {incidents?.map((incident: any) => (
                    <tr key={incident.id} className="border-b border-border transition-colors hover:bg-muted/50">
                      <td className="p-4 align-middle font-medium">#{incident.id}</td>
                      <td className="p-4 align-middle max-w-xs truncate" title={incident.title}>
                        {incident.title}
                      </td>
                      <td className="p-4 align-middle text-mutedForeground">{incident.service}</td>
                      <td className="p-4 align-middle">
                        <Badge 
                          variant={
                            incident.severity === 'critical' ? 'destructive' :
                            incident.severity === 'high' ? 'warning' :
                            incident.severity === 'medium' ? 'default' : 'secondary'
                          }
                        >
                          {incident.severity.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="p-4 align-middle">
                        <Badge variant="outline" className="uppercase">
                          {incident.status}
                        </Badge>
                      </td>
                      <td className="p-4 align-middle text-mutedForeground">
                        {format(new Date(incident.created_at), 'MMM d, yyyy HH:mm')}
                      </td>
                      <td className="p-4 align-middle text-right">
                        <Link to={`/investigations/${incident.id}`}>
                          <Button variant="ghost" size="sm" className="gap-2">
                            <FileSearch className="w-4 h-4" />
                            Investigate
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                  {incidents?.length === 0 && (
                    <tr>
                      <td colSpan={7} className="h-24 text-center text-mutedForeground">
                        No incidents found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
