import { Navigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";


function ProtectedRoute({ children }) {

  const { isAuthenticated, loading } = useAuth();


  // Wait until authentication check finishes
  if (loading) {
    return (
      <div className="auth-loading">
        <div className="loader"></div>
        <p>Checking authentication...</p>
      </div>
    );
  }


  // Redirect unauthenticated users
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }


  // Render the requested protected page
  return children;

}


export default ProtectedRoute;