import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, AlertTriangle, FileSearch, Database, Settings } from 'lucide-react';
import { cn } from '../../lib/utils';

const navItems = [
  { name: 'Dashboard', path: '/', icon: LayoutDashboard },
  { name: 'Incidents', path: '/incidents', icon: AlertTriangle },
  { name: 'Investigations', path: '/investigations/1', icon: FileSearch }, // Temporary link to investigation 1 for testing
  { name: 'Knowledge Base', path: '/knowledge', icon: Database },
  { name: 'Settings', path: '/settings', icon: Settings },
];

export default function Sidebar() {
  const location = useLocation();

  return (
    <div className="w-64 border-r border-border bg-card/50 flex flex-col h-full">
      <div className="p-6">
        <h1 className="text-2xl font-bold text-primary flex items-center gap-2">
          <AlertTriangle className="w-6 h-6" />
          Sentinel AI
        </h1>
      </div>
      
      <nav className="flex-1 px-4 space-y-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path.split('/')[1]));
          
          return (
            <Link
              key={item.name}
              to={item.path}
              className={cn(
                "flex items-center gap-3 px-4 py-3 rounded-lg transition-colors",
                isActive 
                  ? "bg-primary/10 text-primary border border-primary/20" 
                  : "text-mutedForeground hover:bg-secondary hover:text-foreground"
              )}
            >
              <Icon className="w-5 h-5" />
              <span className="font-medium">{item.name}</span>
            </Link>
          );
        })}
      </nav>
      
      <div className="p-4 border-t border-border mt-auto">
        <div className="flex items-center gap-3 px-4 py-2">
          <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">
            OP
          </div>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-foreground">Operator</span>
            <span className="text-xs text-mutedForeground">admin@sentinel.ai</span>
          </div>
        </div>
      </div>
    </div>
  );
}
