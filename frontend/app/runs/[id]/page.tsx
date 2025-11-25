/**
 * Run details page with validation report, filters, and export functionality.
 */
'use client';

import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import { apiClient } from '@/lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Download, Filter, Search, AlertCircle, AlertTriangle, Info, CheckCircle } from 'lucide-react';

interface ValidationIssue {
  row: number | null;
  column: string | null;
  code: string;
  message: string;
  rule: string;
  severity: 'error' | 'warning' | 'info';
  context?: Record<string, any>;
}

interface ValidationProfile {
  format: 'CSV_TALL' | 'CSV_WIDE' | 'JSON';
  header_row: number | null;
  columns: string[] | null;
}

interface ValidationSummary {
  file_id: string | null;
  run_id: string | null;
  profile: ValidationProfile | null;
  totals: Record<string, number>;
  by_severity: Record<string, number>;
  by_rule: Record<string, number>;
  records_checked: number;
}

interface ValidationResult {
  ok: boolean;
  summary: ValidationSummary;
  issues: ValidationIssue[];
  run_id: string;
}

interface RunDetail {
  id: string;
  file_id: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  summary: ValidationResult | null;
}

export default function RunDetailsPage() {
  const params = useParams();
  const runId = params.id as string;
  
  const [runDetail, setRunDetail] = useState<RunDetail | null>(null);
  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filter states
  const [severityFilter, setSeverityFilter] = useState<string[]>([]);
  const [ruleFilter, setRuleFilter] = useState<string[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  
  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 50;

  useEffect(() => {
    if (runId) {
      loadRunDetails();
    }
  }, [runId]);

  const loadRunDetails = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Load run metadata
      const runData = await apiClient.getJson(`/runs/${runId}`);
      setRunDetail(runData);
      
      // Load validation results
      const validationData = await apiClient.getJson(`/runs/${runId}/validation`);
      setValidationResult(validationData);
      
    } catch (err: any) {
      console.error('Failed to load run details:', err);
      setError(err.response?.data?.detail || 'Failed to load run details');
    } finally {
      setLoading(false);
    }
  };

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'error':
        return <AlertCircle className="h-4 w-4 text-red-500" />;
      case 'warning':
        return <AlertTriangle className="h-4 w-4 text-yellow-500" />;
      case 'info':
        return <Info className="h-4 w-4 text-blue-500" />;
      default:
        return <Info className="h-4 w-4 text-gray-500" />;
    }
  };

  const getSeverityBadgeVariant = (severity: string) => {
    switch (severity) {
      case 'error':
        return 'destructive';
      case 'warning':
        return 'secondary';
      case 'info':
        return 'outline';
      default:
        return 'outline';
    }
  };

  const filteredIssues = validationResult?.issues.filter(issue => {
    // Severity filter
    if (severityFilter.length > 0 && !severityFilter.includes(issue.severity)) {
      return false;
    }
    
    // Rule filter
    if (ruleFilter.length > 0 && !ruleFilter.includes(issue.rule)) {
      return false;
    }
    
    // Search term
    if (searchTerm && !issue.message.toLowerCase().includes(searchTerm.toLowerCase()) &&
        !issue.code.toLowerCase().includes(searchTerm.toLowerCase()) &&
        !issue.rule.toLowerCase().includes(searchTerm.toLowerCase())) {
      return false;
    }
    
    return true;
  }) || [];

  const paginatedIssues = filteredIssues.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );

  const totalPages = Math.ceil(filteredIssues.length / itemsPerPage);

  const uniqueRules = Array.from(new Set(validationResult?.issues.map(issue => issue.rule) || []));
  const uniqueSeverities = Array.from(new Set(validationResult?.issues.map(issue => issue.severity) || []));

  if (loading) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <div className="text-muted-foreground">Loading run details...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <Card className="w-full max-w-md">
          <CardContent className="text-center py-8">
            <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
            <h2 className="text-xl font-bold mb-2">Error Loading Run</h2>
            <p className="text-muted-foreground">{error}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!runDetail || !validationResult) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <div className="text-muted-foreground">Run not found</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Validation Report</h1>
          <p className="text-muted-foreground">Run ID: {runId}</p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => window.open(`/api/runs/${runId}/report.json`, '_blank')}
          >
            <Download className="h-4 w-4 mr-2" />
            Export JSON
          </Button>
          <Button
            variant="outline"
            onClick={() => window.open(`/api/runs/${runId}/report.csv`, '_blank')}
          >
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Issues</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{validationResult.summary.totals.total || 0}</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-red-600">Errors</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">
              {validationResult.summary.totals.errors || 0}
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-yellow-600">Warnings</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-yellow-600">
              {validationResult.summary.totals.warnings || 0}
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-blue-600">Info</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">
              {validationResult.summary.totals.infos || 0}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Profile Information */}
      {validationResult.summary.profile && (
        <Card>
          <CardHeader>
            <CardTitle>File Profile</CardTitle>
            <CardDescription>Detected file format and structure</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <Label className="text-sm font-medium">Format</Label>
                <p className="text-sm text-muted-foreground">
                  {validationResult.summary.profile.format}
                </p>
              </div>
              <div>
                <Label className="text-sm font-medium">Header Row</Label>
                <p className="text-sm text-muted-foreground">
                  {validationResult.summary.profile.header_row ?? 'Not detected'}
                </p>
              </div>
              <div>
                <Label className="text-sm font-medium">Columns</Label>
                <p className="text-sm text-muted-foreground">
                  {validationResult.summary.profile.columns?.length || 0} detected
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <Label htmlFor="search">Search</Label>
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="search"
                  placeholder="Search issues..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            
            <div>
              <Label>Severity</Label>
              <Select
                value={severityFilter.join(',')}
                onValueChange={(value) => setSeverityFilter(value ? value.split(',') : [])}
              >
                <SelectTrigger>
                  <SelectValue placeholder="All severities" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All severities</SelectItem>
                  {uniqueSeverities.map(severity => (
                    <SelectItem key={severity} value={severity}>
                      {severity.charAt(0).toUpperCase() + severity.slice(1)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div>
              <Label>Rule</Label>
              <Select
                value={ruleFilter.join(',')}
                onValueChange={(value) => setRuleFilter(value ? value.split(',') : [])}
              >
                <SelectTrigger>
                  <SelectValue placeholder="All rules" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All rules</SelectItem>
                  {uniqueRules.map(rule => (
                    <SelectItem key={rule} value={rule}>
                      {rule}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Issues Table */}
      <Card>
        <CardHeader>
          <CardTitle>Validation Issues</CardTitle>
          <CardDescription>
            Showing {filteredIssues.length} of {validationResult.issues.length} issues
          </CardDescription>
        </CardHeader>
        <CardContent>
          {filteredIssues.length === 0 ? (
            <div className="text-center py-8">
              <CheckCircle className="h-12 w-12 text-green-500 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No Issues Found</h3>
              <p className="text-muted-foreground">
                {validationResult.issues.length === 0 
                  ? 'This validation run completed without any issues.'
                  : 'No issues match the current filters.'
                }
              </p>
            </div>
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Row</TableHead>
                    <TableHead>Column</TableHead>
                    <TableHead>Code</TableHead>
                    <TableHead>Rule</TableHead>
                    <TableHead>Severity</TableHead>
                    <TableHead>Message</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {paginatedIssues.map((issue, index) => (
                    <TableRow key={index}>
                      <TableCell>{issue.row ?? '-'}</TableCell>
                      <TableCell>{issue.column ?? '-'}</TableCell>
                      <TableCell className="font-mono text-sm">{issue.code}</TableCell>
                      <TableCell className="font-mono text-sm">{issue.rule}</TableCell>
                      <TableCell>
                        <Badge variant={getSeverityBadgeVariant(issue.severity)}>
                          <div className="flex items-center gap-1">
                            {getSeverityIcon(issue.severity)}
                            {issue.severity}
                          </div>
                        </Badge>
                      </TableCell>
                      <TableCell className="max-w-md">{issue.message}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              
              {/* Pagination */}
              {totalPages > 1 && (
                <div className="flex justify-between items-center mt-4">
                  <div className="text-sm text-muted-foreground">
                    Page {currentPage} of {totalPages}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                      disabled={currentPage === 1}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
                      disabled={currentPage === totalPages}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}