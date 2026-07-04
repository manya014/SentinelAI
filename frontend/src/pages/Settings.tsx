import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Save } from 'lucide-react';

export default function Settings() {
  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Settings</h1>
        <p className="text-mutedForeground">Manage platform configuration and integrations.</p>
      </div>

      <div className="grid gap-6">
        <Card className="glass">
          <CardHeader>
            <CardTitle>AI Configuration</CardTitle>
            <CardDescription>Configure the LLM provider and models used for investigation.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <label className="text-sm font-medium">Provider</label>
              <select className="w-full max-w-sm bg-background border border-border rounded-md px-3 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50">
                <option>Groq</option>
                <option>OpenAI</option>
                <option>Anthropic</option>
              </select>
            </div>
            
            <div className="grid gap-2">
              <label className="text-sm font-medium">Model</label>
              <select className="w-full max-w-sm bg-background border border-border rounded-md px-3 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50">
                <option>llama-3.1-8b-instant</option>
                <option>llama3-70b-8192</option>
                <option>mixtral-8x7b-32768</option>
              </select>
            </div>

            <div className="grid gap-2">
              <label className="text-sm font-medium">API Key</label>
              <input 
                type="password" 
                defaultValue=""
                placeholder="Enter your Groq API Key"
                className="w-full max-w-sm bg-background border border-border rounded-md px-3 py-2 text-sm text-foreground focus:outline-none focus:border-primary/50"
              />
            </div>
            
            <Button className="mt-4 gap-2">
              <Save className="w-4 h-4" />
              Save Configuration
            </Button>
          </CardContent>
        </Card>

        <Card className="glass">
          <CardHeader>
            <CardTitle>Appearance</CardTitle>
            <CardDescription>Customize the interface.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-2">
              <label className="text-sm font-medium">Theme</label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2">
                  <input type="radio" name="theme" value="dark" defaultChecked className="text-primary focus:ring-primary" />
                  Dark (Sentinel Default)
                </label>
                <label className="flex items-center gap-2">
                  <input type="radio" name="theme" value="light" className="text-primary focus:ring-primary" disabled />
                  Light (Coming Soon)
                </label>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
