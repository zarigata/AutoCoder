import React from 'react';
import './Sidebar.css';

interface SidebarProps {
    activeView: string;
    onViewChange: (view: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeView, onViewChange }) => {
    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: '📊' },
        { id: 'planning', label: 'Planning', icon: '📝' },
        { id: 'execution', label: 'Execution', icon: '⚡' },
        { id: 'chat', label: 'Chat', icon: '💬' },
        { id: 'monitoring', label: 'Monitoring', icon: '📡' },
        { id: 'settings', label: 'Settings', icon: '⚙️' },
    ];

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <span className="logo-icon">🤖</span>
                <span className="logo-text">AutoCoder</span>
            </div>

            <nav className="nav-links">
                {menuItems.map((item) => (
                    <div
                        key={item.id}
                        className={`nav-item ${activeView === item.id ? 'active' : ''}`}
                        onClick={() => onViewChange(item.id)}
                    >
                        <span className="nav-icon">{item.icon}</span>
                        <span className="nav-label">{item.label}</span>
                    </div>
                ))}
            </nav>

            <div className="sidebar-footer">
                <div className="user-profile">
                    <div className="user-avatar">AD</div>
                    <div className="user-info">
                        <span className="user-name">Admin User</span>
                        <span className="user-status">● Online</span>
                    </div>
                </div>
            </div>
        </aside>
    );
};
