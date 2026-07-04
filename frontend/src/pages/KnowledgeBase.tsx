import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { UploadCloud, File, Search, RefreshCw } from 'lucide-react';
import { useState } from 'react';

export default function KnowledgeBase() {
  const [isUploading, setIsUploading] = useState(false);

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Knowledge Base</h1>
          <p className="text-mutedForeground">Manage runbooks, incident reports, and system architecture docs.</p>
        </div>
        <Button onClick={() => setIsUploading(true)} className="gap-2">
          <UploadCloud className="w-4 h-4" />
          Upload Document
        </Button>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <Card className="glass">
            <CardHeader className="flex flex-row items-center justify-between pb-4">
              <div className="relative w-full max-w-md">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-mutedForeground" />
                <input
                  type="text"
                  placeholder="Search knowledge base..."
                  className="w-full bg-background border border-border rounded-md pl-10 pr-4 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50"
                />
              </div>
              <Button variant="outline" size="icon">
                <RefreshCw className="w-4 h-4" />
              </Button>
            </CardHeader>
            <CardContent>
              <div className="rounded-md border border-border">
                <table className="w-full text-sm">
                  <thead className="bg-muted/50 border-b border-border">
                    <tr>
                      <th className="h-10 px-4 text-left font-medium text-mutedForeground">Filename</th>
                      <th className="h-10 px-4 text-left font-medium text-mutedForeground">Type</th>
                      <th className="h-10 px-4 text-left font-medium text-mutedForeground">Source</th>
                      <th className="h-10 px-4 text-right font-medium text-mutedForeground">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b border-border hover:bg-muted/30">
                      <td className="p-4 flex items-center gap-2">
                        <File className="w-4 h-4 text-primary" />
                        payment_api_500.md
                      </td>
                      <td className="p-4 text-mutedForeground">Runbook</td>
                      <td className="p-4 text-mutedForeground">Confluence</td>
                      <td className="p-4 text-right">
                        <Button variant="ghost" size="sm">View</Button>
                      </td>
                    </tr>
                    <tr className="hover:bg-muted/30">
                      <td className="p-4 flex items-center gap-2">
                        <File className="w-4 h-4 text-primary" />
                        v1_8_2_payment_api.md
                      </td>
                      <td className="p-4 text-mutedForeground">Release Note</td>
                      <td className="p-4 text-mutedForeground">GitHub</td>
                      <td className="p-4 text-right">
                        <Button variant="ghost" size="sm">View</Button>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="glass">
            <CardHeader>
              <CardTitle>Storage Stats</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-sm text-mutedForeground">Total Documents</span>
                <span className="font-bold">9</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-mutedForeground">Vector Chunks</span>
                <span className="font-bold">142</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-mutedForeground">Storage Used</span>
                <span className="font-bold">1.2 MB</span>
              </div>
              <div className="w-full bg-secondary rounded-full h-2 mt-2">
                <div className="bg-primary h-2 rounded-full" style={{ width: '15%' }}></div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="glass">
            <CardHeader>
              <CardTitle>Sync Status</CardTitle>
              <CardDescription>External knowledge sources</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between items-center text-sm">
                <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-success"></span> Confluence</span>
                <span className="text-mutedForeground">2 hrs ago</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-success"></span> GitHub Wiki</span>
                <span className="text-mutedForeground">5 mins ago</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
