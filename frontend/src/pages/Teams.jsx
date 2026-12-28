import { useCallback, useEffect, useState } from "react";
import AdminLayout from "../components/AdminLayout";
import {
  addTeamMember,
  createTeam,
  deleteTeam,
  getTeamMembers,
  getTeams,
  removeTeamMember,
  updateTeam,
  updateTeamMemberRole,
} from "../services/api";

function Teams() {
  const [teams, setTeams] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [members, setMembers] = useState([]);
  const [teamName, setTeamName] = useState("");
  const [memberEmail, setMemberEmail] = useState("");
  const [memberRole, setMemberRole] = useState("member");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const selectedTeam = teams.find((team) => team.id === selectedId);
  const canManage = ["owner", "admin", "super_admin"].includes(selectedTeam?.role);

  const loadTeams = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getTeams();
      const list = Array.isArray(data) ? data : [];
      setTeams(list);
      setSelectedId((current) => list.some((team) => team.id === current) ? current : list[0]?.id || "");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadMembers = useCallback(async (teamId) => {
    if (!teamId) { setMembers([]); return; }
    try { setMembers(await getTeamMembers(teamId)); }
    catch (requestError) { setError(requestError.message); }
  }, []);

  useEffect(() => { loadTeams(); }, [loadTeams]);
  useEffect(() => { loadMembers(selectedId); }, [loadMembers, selectedId]);

  async function submitTeam(event) {
    event.preventDefault();
    try {
      await createTeam(teamName.trim());
      setTeamName("");
      setNotice("Team created.");
      await loadTeams();
    } catch (requestError) { setError(requestError.message); }
  }

  async function submitMember(event) {
    event.preventDefault();
    try {
      await addTeamMember(selectedId, memberEmail.trim(), memberRole);
      setMemberEmail("");
      setNotice("Team member added.");
      await loadMembers(selectedId);
    } catch (requestError) { setError(requestError.message); }
  }

  async function renameTeam() {
    const newName = window.prompt("New team name", selectedTeam?.name || "");
    if (!newName || !newName.trim()) return;
    try { await updateTeam(selectedId, newName.trim()); setNotice("Team updated."); await loadTeams(); }
    catch (requestError) { setError(requestError.message); }
  }

  async function removeTeam() {
    if (!window.confirm(`Deactivate team “${selectedTeam?.name}”? Teams with assigned monitors cannot be deactivated.`)) return;
    try { await deleteTeam(selectedId); setNotice("Team deactivated."); await loadTeams(); }
    catch (requestError) { setError(requestError.message); }
  }

  async function removeMember(member) {
    if (!window.confirm(`Remove ${member.email} from this team?`)) return;
    try { await removeTeamMember(selectedId, member.user_id); setNotice("Member removed."); await loadMembers(selectedId); }
    catch (requestError) { setError(requestError.message); }
  }

  async function changeMemberRole(member, role) {
    try {
      await updateTeamMemberRole(selectedId, member.user_id, role);
      setNotice("Team role updated.");
      await loadMembers(selectedId);
    } catch (requestError) { setError(requestError.message); }
  }

  return (
    <AdminLayout title="Team Management">
      <div className="admin-intro"><div><h2>Teams</h2><p>Share monitor visibility through explicit team memberships.</p></div><button className="admin-primary-button" onClick={loadTeams} disabled={loading}>Refresh</button></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      {notice && <div className="admin-notice" role="status">{notice}</div>}
      <div className="admin-two-column">
        <article className="admin-panel">
          <div className="admin-panel-heading"><div><h2>Your teams</h2><p>Membership controls resource visibility.</p></div></div>
          <form className="admin-inline-form" onSubmit={submitTeam}><label htmlFor="team-name">Create a team</label><input id="team-name" value={teamName} onChange={(event) => setTeamName(event.target.value)} minLength={2} maxLength={120} required placeholder="Team name"/><button type="submit">Create</button></form>
          {loading ? <div className="admin-empty">Loading teams…</div> : teams.length ? <div className="admin-team-list">{teams.map((team) => <button key={team.id} className={selectedId === team.id ? "admin-team-option selected" : "admin-team-option"} onClick={() => setSelectedId(team.id)}><span><strong>{team.name}</strong><small>{team.member_count} member(s) · {team.role || "member"}</small></span></button>)}</div> : <div className="admin-empty">No teams yet. Create one to share monitors.</div>}
        </article>
        <article className="admin-panel">
          <div className="admin-panel-heading"><div><h2>{selectedTeam?.name || "Team members"}</h2><p>{selectedTeam ? `Your team role: ${selectedTeam.role}` : "Select a team to manage members."}</p></div>{canManage && selectedTeam && <div className="admin-actions"><button onClick={renameTeam}>Rename</button><button className="admin-danger-button" onClick={removeTeam}>Deactivate</button></div>}</div>
          {selectedTeam && canManage && <form className="admin-inline-form admin-member-form" onSubmit={submitMember}><label htmlFor="member-email">Add existing user</label><input id="member-email" type="email" value={memberEmail} onChange={(event) => setMemberEmail(event.target.value)} required placeholder="account@example.com"/><select aria-label="Team role" value={memberRole} onChange={(event) => setMemberRole(event.target.value)}><option value="member">Member</option><option value="admin">Team admin</option></select><button type="submit">Add</button></form>}
          {members.length ? <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Member</th><th>Team role</th>{canManage && <th>Action</th>}</tr></thead><tbody>{members.map((member) => <tr key={member.user_id}><td><strong>{member.name}</strong><small>{member.email}</small></td><td>{canManage && member.role !== "owner" ? <select aria-label={`Set team role for ${member.email}`} value={member.role} onChange={(event) => changeMemberRole(member, event.target.value)}><option value="member">Member</option><option value="admin">Team admin</option></select> : member.role}</td>{canManage && <td><button className="admin-danger-button" disabled={member.role === "owner"} onClick={() => removeMember(member)}>Remove</button></td>}</tr>)}</tbody></table></div> : selectedTeam ? <div className="admin-empty">No team members are visible.</div> : null}
        </article>
      </div>
    </AdminLayout>
  );
}

export default Teams;
