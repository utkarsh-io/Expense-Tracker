import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth'
import { LoginPage } from './features/auth/LoginPage'
import { RegisterPage } from './features/auth/RegisterPage'
import { DashboardPage } from './features/dashboard/DashboardPage'
import { GroupsListPage } from './features/groups/GroupsListPage'
import { NewGroupPage } from './features/groups/NewGroupPage'
import { GroupDetailPage } from './features/groups/GroupDetailPage'
import { GroupSettingsPage } from './features/groups/GroupSettingsPage'
import { RecurringSchedulePage } from './features/groups/RecurringSchedulePage'
import { GroupPickerPage } from './features/groups/GroupPickerPage'
import { ActivityPage } from './features/activity/ActivityPage'
import { SettlementDetailPage } from './features/settlements/SettlementDetailPage'
import { InviteAcceptPage } from './features/groups/InviteAcceptPage'
import { ExpenseDetailPage } from './features/expenses/ExpenseDetailPage'
import { TransactionEditorPage } from './features/expenses/TransactionEditorPage'
import { SettlementsPage } from './features/settlements/SettlementsPage'
import { RequestsPage } from './features/settlements/RequestsPage'
import { ProfilePage } from './features/profile/ProfilePage'
import { MainTabShell, DetailShell } from './components/layout/AppShell'
import './App.css'

function AppRoutes() {
  return (
    <div className="route-stage">
      <Routes>
        {/* Auth routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/invite/:token"
          element={
            <div className="app-shell">
              <main className="page-content">
                <InviteAcceptPage />
              </main>
            </div>
          }
        />

        {/* Browsing pages share one persistent navigation bar. */}
        <Route element={<MainTabShell />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/overview" element={<Navigate to="/" replace />} />
          <Route path="/groups" element={<GroupsListPage />} />
          <Route path="/activity" element={<ActivityPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/requests" element={<RequestsPage />} />
          <Route path="/groups/:groupId" element={<GroupDetailPage view="expenses" />} />
          <Route path="/groups/:groupId/balances" element={<GroupDetailPage view="balances" />} />
          <Route path="/groups/:groupId/settings" element={<GroupSettingsPage />} />
          <Route path="/groups/:groupId/recurring/:ruleId" element={<RecurringSchedulePage />} />
          <Route path="/groups/:groupId/expenses/:expenseId" element={<ExpenseDetailPage />} />
          <Route path="/groups/:groupId/settlements" element={<SettlementsPage />} />
          <Route path="/groups/:groupId/settlements/:settlementId" element={<SettlementDetailPage />} />
        </Route>

        {/* Create and edit flows keep the extra room and avoid accidental navigation. */}
        <Route element={<DetailShell />}>
          <Route path="/groups/new" element={<NewGroupPage />} />
          <Route path="/choose-group" element={<GroupPickerPage />} />
          <Route path="/groups/:groupId/transactions/new" element={<TransactionEditorPage />} />
        </Route>

        {/* Catch-all redirect */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
