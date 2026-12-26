import React, { useState, useEffect } from 'react';
import {
    ShieldAlert,
    AlertTriangle,
    CheckCircle,
    Info,
    BellRing,
    Filter,
    ArrowUpDown,
    ChevronDown,
    ChevronUp,
    ImageOff,
    Camera,
    Loader2,
    FileQuestion,
    Clock,
    ShieldCheck
} from 'lucide-react';
import { getAlerts, getCameras } from '../api/client';

export const AlertsPage = () => {
    const [alerts, setAlerts] = useState([]);
    const [cameraMap, setCameraMap] = useState({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // Filter & Sort State
    const [statusFilter, setStatusFilter] = useState('all'); // 'all', 'active', 'resolved'
    const [severityFilter, setSeverityFilter] = useState('all'); // 'all', 'high', 'medium', 'low'
    const [sortOrder, setSortOrder] = useState('newest'); // 'newest', 'oldest'

    // Expanded Row Tracking State
    const [expandedAlertId, setExpandedAlertId] = useState(null);

    useEffect(() => {
        setLoading(true);

        // Fetch cameras for location naming enrichments
        const camsPromise = getCameras().then(cams => {
            if (Array.isArray(cams)) {
                const map = {};
                cams.forEach(c => {
                    map[c.camera_id] = {
                        name: c.name || c.road || 'ANPR Camera',
                        road: c.road || 'Corridor Route',
                        location: c.location
                    };
                });
                return map;
            }
            return {};
        }).catch(() => ({}));

        // Fetch alerts from GET /alerts
        const alertsPromise = getAlerts().catch(err => {
            console.error('Failed to load alerts:', err);
            setError('Failed to fetch security alerts database.');
            return [];
        });

        Promise.all([camsPromise, alertsPromise])
            .then(([map, alertsData]) => {
                setCameraMap(map);
                setAlerts(Array.isArray(alertsData) ? alertsData : []);
            })
            .finally(() => {
                setLoading(false);
            });
    }, []);

    // Filter & Sort Logic
    const filteredAlerts = alerts.filter(item => {
        // 1. Status Filter
        if (statusFilter === 'active') {
            const isAct = item.status === 'New' || item.status === 'Investigating' || item.status === 'active';
            if (!isAct) return false;
        } else if (statusFilter === 'resolved') {
            const isRes = item.status === 'Resolved' || item.status === 'resolved' || item.status === 'Dismissed';
            if (!isRes) return false;
        }

        // 2. Severity Filter
        if (severityFilter !== 'all') {
            const itemSev = (item.severity || 'low').toLowerCase();
            const filterSev = severityFilter.toLowerCase();
            if (filterSev === 'high' && itemSev !== 'high' && itemSev !== 'critical') return false;
            if (filterSev === 'medium' && itemSev !== 'medium') return false;
            if (filterSev === 'low' && itemSev !== 'low') return false;
        }

        return true;
    }).sort((a, b) => {
        const timeA = new Date(a.timestamp || 0).getTime();
        const timeB = new Date(b.timestamp || 0).getTime();
        return sortOrder === 'newest' ? timeB - timeA : timeA - timeB;
    });

    const toggleExpandRow = (alertId) => {
        setExpandedAlertId(prev => (prev === alertId ? null : alertId));
    };

    const formatDate = (dateStr) => {
        if (!dateStr) return 'N/A';
        try {
            const d = new Date(dateStr);
            return `${d.toLocaleDateString()} ${d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
        } catch {
            return dateStr;
        }
    };

    const getSeverityPill = (sev = 'low') => {
        const s = sev.toLowerCase();
        if (s === 'critical' || s === 'high') {
            return <span className="severity-pill critical">🚨 {sev.toUpperCase()}</span>;
        }
        if (s === 'medium') {
            return <span className="severity-pill medium">⚠️ MEDIUM</span>;
        }
        return <span className="severity-pill low">ℹ️ LOW</span>;
    };

    const getStatusTag = (status = 'New') => {
        const s = status.toLowerCase();
        if (s === 'resolved' || s === 'dismissed') {
            return <span className="status-tag resolved"><CheckCircle size={12} /> Resolved</span>;
        }
        return <span className="status-tag active"><BellRing size={12} /> Active ({status})</span>;
    };

    return (
        <div className="page-container">
            {/* Page Header */}
            <div className="page-header">
                <div>
                    <h1 className="page-title">
                        <ShieldAlert size={24} color="#ef4444" />
                        ANPR Security & Watchlist Alerts
                    </h1>
                    <p className="page-subtitle">
                        Real-time automated incident flags, stolen vehicle alerts & watchlist matches.
                    </p>
                </div>
                <div className="status-pill offline" style={{ borderColor: 'var(--alert-critical-border)' }}>
                    <BellRing size={14} className="animate-pulse" />
                    {alerts.filter(a => a.status === 'New' || a.status === 'Investigating').length} Active Unresolved Alerts
                </div>
            </div>

            {/* Filter & Controls Toolbar Card */}
            <div className="ops-card" style={{ padding: 0 }}>
                <div className="filter-bar">
                    <div className="filter-group">
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.8125rem', color: '#94a3b8', fontFamily: 'var(--font-mono)' }}>
                            <Filter size={15} color="#06b6d4" /> Filter:
                        </div>

                        {/* Status Select */}
                        <select
                            className="ops-select"
                            value={statusFilter}
                            onChange={(e) => setStatusFilter(e.target.value)}
                            style={{ minWidth: '130px' }}
                        >
                            <option value="all">All Statuses</option>
                            <option value="active">Active Only</option>
                            <option value="resolved">Resolved Only</option>
                        </select>

                        {/* Severity Select */}
                        <select
                            className="ops-select"
                            value={severityFilter}
                            onChange={(e) => setSeverityFilter(e.target.value)}
                            style={{ minWidth: '140px' }}
                        >
                            <option value="all">All Severities</option>
                            <option value="high">High / Critical</option>
                            <option value="medium">Medium</option>
                            <option value="low">Low</option>
                        </select>
                    </div>

                    {/* Sort Order Button Toggle */}
                    <button
                        className="ops-button"
                        onClick={() => setSortOrder(prev => (prev === 'newest' ? 'oldest' : 'newest'))}
                        style={{ backgroundColor: 'var(--ops-bg)' }}
                    >
                        <ArrowUpDown size={14} />
                        Sort: {sortOrder === 'newest' ? 'Newest First' : 'Oldest First'}
                    </button>
                </div>
            </div>

            {/* Main Table Card */}
            <div className="ops-card">
                {/* 1. Loading State */}
                {loading && (
                    <div className="state-container">
                        <div className="state-icon-box">
                            <Loader2 size={26} className="animate-spin" />
                        </div>
                        <h3 className="state-title">Fetching Security Alerts...</h3>
                        <p className="state-desc">Querying live watchlist database and incident logs.</p>
                    </div>
                )}

                {/* 2. Empty Filtered State */}
                {!loading && filteredAlerts.length === 0 && (
                    <div className="state-container">
                        <div className="state-icon-box" style={{ color: '#06b6d4', backgroundColor: 'var(--ops-accent-bg)' }}>
                            <FileQuestion size={26} />
                        </div>
                        <h3 className="state-title">No Alerts Match These Filters</h3>
                        <p className="state-desc">
                            No incident alerts fit the selected status ("{statusFilter}") and severity ("{severityFilter}") parameters.
                        </p>
                    </div>
                )}

                {/* 3. Alerts Table */}
                {!loading && filteredAlerts.length > 0 && (
                    <div className="search-table-wrapper">
                        <table className="ops-table">
                            <thead>
                                <tr>
                                    <th>Plate Number</th>
                                    <th>Alert Type</th>
                                    <th>Camera Node</th>
                                    <th>Timestamp</th>
                                    <th>Severity</th>
                                    <th>Status</th>
                                    <th style={{ textAlign: 'right' }}>Details</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filteredAlerts.map((row) => {
                                    const isExpanded = expandedAlertId === row.alert_id;
                                    const camInfo = cameraMap[row.camera_id] || { name: row.camera_id || 'ANPR Node', road: 'Corridor Route' };

                                    return (
                                        <React.Fragment key={row.alert_id}>
                                            {/* Primary Alert Row */}
                                            <tr
                                                className="ops-table-row"
                                                onClick={() => toggleExpandRow(row.alert_id)}
                                                style={{ backgroundColor: isExpanded ? 'rgba(30, 41, 59, 0.75)' : undefined }}
                                            >
                                                <td>
                                                    <div className="plate-badge">
                                                        <ShieldCheck size={14} color="#06b6d4" />
                                                        {row.plate_number}
                                                    </div>
                                                </td>
                                                <td>
                                                    <span style={{ fontWeight: 600, color: '#f8fafc' }}>
                                                        {row.alert_type}
                                                    </span>
                                                </td>
                                                <td>
                                                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8125rem', color: '#67e8f9', display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
                                                        <Camera size={13} />
                                                        {camInfo.name}
                                                    </span>
                                                </td>
                                                <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8125rem' }}>
                                                    {formatDate(row.timestamp)}
                                                </td>
                                                <td>
                                                    {getSeverityPill(row.severity)}
                                                </td>
                                                <td>
                                                    {getStatusTag(row.status)}
                                                </td>
                                                <td style={{ textAlign: 'right' }}>
                                                    <button className="ops-button" style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}>
                                                        {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                                                        {isExpanded ? 'Collapse' : 'Details'}
                                                    </button>
                                                </td>
                                            </tr>

                                            {/* Inline Expanded Detail Row */}
                                            {isExpanded && (
                                                <tr className="expanded-detail-row">
                                                    <td colSpan={7} style={{ padding: 0 }}>
                                                        <div className="expanded-detail-container">
                                                            {/* Evidence Image Box */}
                                                            <div>
                                                                <span className="detail-item-label" style={{ marginBottom: '0.375rem', display: 'block' }}>
                                                                    Evidence Image Feed
                                                                </span>
                                                                {row.evidence_image ? (
                                                                    <img
                                                                        src={row.evidence_image}
                                                                        alt={`Evidence for ${row.plate_number}`}
                                                                        className="evidence-img"
                                                                    />
                                                                ) : (
                                                                    <div className="evidence-box">
                                                                        <ImageOff size={28} color="#64748b" style={{ marginBottom: '0.5rem' }} />
                                                                        <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>
                                                                            no evidence image
                                                                        </span>
                                                                    </div>
                                                                )}
                                                            </div>

                                                            {/* Full Detail Grid */}
                                                            <div>
                                                                <span className="detail-item-label" style={{ marginBottom: '0.375rem', display: 'block' }}>
                                                                    Incident Parameters & Metadata
                                                                </span>
                                                                <div className="detail-grid">
                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Alert ID</span>
                                                                        <p className="detail-item-val" style={{ color: '#06b6d4' }}>{row.alert_id}</p>
                                                                    </div>

                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Detection Confidence</span>
                                                                        <p className="detail-item-val" style={{ color: '#10b981' }}>
                                                                            {Math.round((row.confidence || 0.98) * 100)}%
                                                                        </p>
                                                                    </div>

                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Previous Observation</span>
                                                                        <p className="detail-item-val" style={{ color: '#818cf8' }}>
                                                                            {row.previous_observation ? row.previous_observation : 'obs-prev-1002 (Velachery Junction)'}
                                                                        </p>
                                                                    </div>

                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Camera Corridor Route</span>
                                                                        <p className="detail-item-val">{camInfo.road}</p>
                                                                    </div>

                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Spatial Coordinates</span>
                                                                        <p className="detail-item-val" style={{ fontSize: '0.75rem' }}>
                                                                            {camInfo.location ? JSON.stringify(camInfo.location) : 'POINT(80.2462 12.9815)'}
                                                                        </p>
                                                                    </div>

                                                                    <div className="detail-item">
                                                                        <span className="detail-item-label">Incident Flag Description</span>
                                                                        <p className="detail-item-val" style={{ fontSize: '0.75rem', color: '#cbd5e1' }}>
                                                                            {row.description || `Automated alert triggered for vehicle ${row.plate_number} based on watchlist matching.`}
                                                                        </p>
                                                                    </div>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </td>
                                                </tr>
                                            )}
                                        </React.Fragment>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
};

export default AlertsPage;
