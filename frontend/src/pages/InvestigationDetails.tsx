import { useParams } from 'react-router-dom';
import { useQuery, useMutation } from '@tanstack/react-query';
import { api } from '../api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Spinner } from '../components/ui/Spinner';
import { CircularGauge } from '../components/ui/CircularGauge';
import { motion, AnimatePresence } from 'framer-motion';
import { Play, CheckCircle2, Circle, Clock, FileText, AlertTriangle, ShieldCheck } from 'lucide-react';
import { format } from 'date-fns';
import { useState, useEffect } from 'react';
import { cn } from '../lib/utils';

const STAGES = [
  { id: 'PENDING', label: 'Pending', icon: Clock },
  { id: 'COLLECTING_EVIDENCE', label: 'Collecting Evidence', icon: FileText },
  { id: 'BUILDING_TIMELINE', label: 'Building Timeline', icon: Clock },
  { id: 'ANALYZING_ROOT_CAUSE', label: 'Root Cause Analysis', icon: AlertTriangle },
  { id: 'GENERATING_RECOMMENDATIONS', label: 'Generating Recommendations', icon: ShieldCheck },
  { id: 'EVALUATING_CONFIDENCE', label: 'Evaluating Confidence', icon: CheckCircle2 },
  { id: 'GENERATING_REPORT', label: 'Generating Report', icon: FileText },
  { id: 'COMPLETED', label: 'Completed', icon: CheckCircle2 },
];

export default function InvestigationDetails() {
  const { id } = useParams();
  const [activeTab, setActiveTab] = useState<'report' | 'timeline' | 'evidence' | 'metrics'>('report');

  const { data: incident, isLoading: isLoadingIncident } = useQuery({
    queryKey: ['incident', id],
    queryFn: async () => {
      const res = await api.get(`/incidents/${id}`);
      return res.data;
    }
  });

  const { data: investigation, isLoading: isLoadingInv, refetch } = useQuery({
    queryKey: ['investigation', id],
    queryFn: async () => {
      try {
        const res = await api.get(`/investigations/incident/${id}`);
        return res.data;
      } catch (err: any) {
        if (err.response?.status === 404) return null;
        throw err;
      }
    },
    refetchInterval: (query: any) => {
      const stateData = query?.state?.data;
      if (stateData && ['COMPLETED', 'FAILED'].includes(stateData.status)) return false;
      return 2000;
    },
  });

  const startInvestigation = useMutation({
    mutationFn: async () => {
      const res = await api.post(`/investigations/${id}/start`);
      return res.data;
    },
    onSuccess: () => {
      refetch();
    }
  });

  if (isLoadingIncident || (isLoadingInv && investigation === undefined)) {
    return <div className="flex h-full items-center justify-center"><Spinner className="w-8 h-8" /></div>;
  }

  const currentStageIndex = investigation 
    ? STAGES.findIndex(s => s.id === investigation.status)
    : -1;

  const isCompleted = investigation?.status === 'COMPLETED';

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <h1 className="text-3xl font-bold tracking-tight">Investigation: {incident?.title}</h1>
            <Badge variant={incident?.severity === 'critical' ? 'destructive' : 'warning'}>
              {incident?.severity.toUpperCase()}
            </Badge>
          </div>
          <p className="text-mutedForeground max-w-3xl">{incident?.description}</p>
        </div>
        {!investigation && (
          <Button onClick={() => startInvestigation.mutate()} disabled={startInvestigation.isPending} className="gap-2">
            {startInvestigation.isPending ? <Spinner /> : <Play className="w-4 h-4" />}
            Start Investigation
          </Button>
        )}
      </div>

      {investigation && (
        <Card className="glass overflow-hidden">
          <div className="p-6 bg-secondary/30 border-b border-border">
            <h3 className="font-medium mb-4">Investigation Progress</h3>
            <div className="flex items-center justify-between">
              {STAGES.map((stage, index) => {
                const Icon = stage.icon;
                const isPast = index < currentStageIndex || isCompleted;
                const isCurrent = index === currentStageIndex && !isCompleted;
                const isFuture = index > currentStageIndex && !isCompleted;

                return (
                  <div key={stage.id} className="flex flex-col items-center relative z-10">
                    <motion.div 
                      initial={{ scale: 0.8, opacity: 0 }}
                      animate={{ scale: 1, opacity: 1 }}
                      className={cn(
                        "w-10 h-10 rounded-full flex items-center justify-center transition-colors duration-500",
                        isPast ? "bg-primary text-primaryForeground" : 
                        isCurrent ? "bg-primary/20 text-primary border-2 border-primary animate-pulse" : 
                        "bg-secondary text-mutedForeground"
                      )}
                    >
                      {isPast ? <CheckCircle2 className="w-5 h-5" /> : <Icon className="w-5 h-5" />}
                    </motion.div>
                    <span className={cn(
                      "text-xs mt-2 font-medium max-w-[80px] text-center",
                      isCurrent ? "text-primary" : "text-mutedForeground"
                    )}>
                      {stage.label}
                    </span>
                  </div>
                );
              })}
              {/* Progress Line */}
              <div className="absolute left-10 right-10 top-11 h-0.5 bg-secondary -z-0">
                <motion.div 
                  className="h-full bg-primary"
                  initial={{ width: '0%' }}
                  animate={{ width: `${(Math.max(0, currentStageIndex) / (STAGES.length - 1)) * 100}%` }}
                  transition={{ duration: 0.5 }}
                />
              </div>
            </div>
          </div>
        </Card>
      )}

      {isCompleted && investigation.report_json && (
        <div className="space-y-6">
          {/* Navigation Tabs */}
          <div className="flex items-center gap-2 border-b border-border pb-px">
            {['report', 'timeline', 'evidence', 'metrics'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab as any)}
                className={cn(
                  "px-4 py-2 text-sm font-medium capitalize border-b-2 transition-colors",
                  activeTab === tab 
                    ? "border-primary text-primary" 
                    : "border-transparent text-mutedForeground hover:text-foreground hover:border-border"
                )}
              >
                {tab}
              </button>
            ))}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
            >
              {activeTab === 'report' && (
                <div className="grid md:grid-cols-3 gap-6">
                  <div className="md:col-span-2 space-y-6">
                    <Card className="glass">
                      <CardHeader>
                        <CardTitle>Executive Summary</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <p className="text-foreground leading-relaxed">{investigation.report_json.executive_summary}</p>
                        <div className="mt-4 p-4 rounded-md bg-destructive/10 border border-destructive/20 text-destructive-foreground">
                          <strong className="block mb-1 text-destructive">Business Impact</strong>
                          {investigation.report_json.business_impact}
                        </div>
                      </CardContent>
                    </Card>

                    <Card className="glass">
                      <CardHeader>
                        <CardTitle>Root Cause Analysis</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div>
                          <h4 className="font-semibold text-primary mb-1">Root Cause</h4>
                          <p className="text-foreground">{investigation.report_json.root_cause}</p>
                        </div>
                        <div>
                          <h4 className="font-semibold text-primary mb-1">Reasoning</h4>
                          <p className="text-foreground leading-relaxed">{investigation.report_json.reasoning}</p>
                        </div>
                      </CardContent>
                    </Card>

                    <Card className="glass">
                      <CardHeader>
                        <CardTitle>Recommendations</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-6">
                        <div>
                          <h4 className="font-semibold text-warning mb-2 flex items-center gap-2">
                            <AlertTriangle className="w-4 h-4" /> Immediate Actions
                          </h4>
                          <ul className="list-disc pl-5 space-y-1 text-foreground">
                            {investigation.report_json.immediate_actions.map((act: string, i: number) => <li key={i}>{act}</li>)}
                          </ul>
                        </div>
                        <div>
                          <h4 className="font-semibold text-success mb-2 flex items-center gap-2">
                            <ShieldCheck className="w-4 h-4" /> Preventive Measures
                          </h4>
                          <ul className="list-disc pl-5 space-y-1 text-foreground">
                            {investigation.report_json.preventive_measures.map((act: string, i: number) => <li key={i}>{act}</li>)}
                          </ul>
                        </div>
                      </CardContent>
                    </Card>
                  </div>

                  <div className="space-y-6">
                    <Card className="glass">
                      <CardHeader className="text-center pb-2">
                        <CardTitle>AI Confidence</CardTitle>
                      </CardHeader>
                      <CardContent className="flex flex-col items-center pt-4">
                        <CircularGauge value={investigation.report_json.confidence_score} size={140} strokeWidth={12} />
                        <p className="text-sm text-center text-mutedForeground mt-6 leading-relaxed">
                          {investigation.report_json.confidence_explanation}
                        </p>
                      </CardContent>
                    </Card>
                    
                    <Card className="glass">
                      <CardHeader>
                        <CardTitle>References</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <ul className="space-y-2">
                          {investigation.report_json.references.map((ref: string, i: number) => (
                            <li key={i} className="flex items-start gap-2 text-sm">
                              <FileText className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                              <span className="text-mutedForeground break-all">{ref}</span>
                            </li>
                          ))}
                        </ul>
                      </CardContent>
                    </Card>
                  </div>
                </div>
              )}

              {activeTab === 'timeline' && (
                <Card className="glass">
                  <CardHeader>
                    <CardTitle>Incident Timeline</CardTitle>
                    <CardDescription>Chronological sequence of events reconstructed from evidence.</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="relative pl-6 border-l-2 border-border space-y-8 mt-4">
                      {investigation.timeline_data?.events.map((event: any, i: number) => (
                        <div key={i} className="relative">
                          <div className="absolute -left-[33px] top-1 w-4 h-4 rounded-full bg-primary ring-4 ring-background" />
                          <div className="flex flex-col gap-1">
                            <span className="text-sm font-semibold text-primary">{event.timestamp || 'Unknown Time'}</span>
                            <p className="text-foreground">{event.description}</p>
                            <span className="text-xs text-mutedForeground flex items-center gap-1 mt-1">
                              <FileText className="w-3 h-3" /> Source: {event.source}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}

              {activeTab === 'metrics' && (
                <div className="grid md:grid-cols-2 gap-6">
                  <Card className="glass">
                    <CardHeader>
                      <CardTitle>Execution Times</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-4">
                        {Object.entries(investigation.execution_times || {}).map(([stage, time]: any) => (
                          <div key={stage} className="flex items-center justify-between">
                            <span className="text-sm text-mutedForeground">{stage}</span>
                            <span className="font-mono text-sm">{time.toFixed(2)}s</span>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card className="glass">
                    <CardHeader>
                      <CardTitle>Retrieval Metrics</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-4">
                        {Object.entries(investigation.retrieval_metrics || {}).map(([metric, val]: any) => (
                          <div key={metric} className="flex items-center justify-between">
                            <span className="text-sm text-mutedForeground capitalize">{metric.replace(/_/g, ' ')}</span>
                            <span className="font-mono text-sm">{val}</span>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
