import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  getToken,
  getCurrentUser,
  loginUser,
  logoutUser,
  registerUser,
  apiRequest,
} from "../services/api";


const AuthContext = createContext(null);


export function AuthProvider({ children }) {

  const [user, setUser] = useState(null);

  const [loading, setLoading] = useState(true);


  // CHECK EXISTING AUTHENTICATION

  useEffect(() => {

    async function checkAuthentication() {

      const token = getToken();

      if (!token) {

        setLoading(false);

        return;
      }

      try {

        const currentUser = await getCurrentUser();

        setUser(currentUser);

      } catch {

        logoutUser();

        setUser(null);

      } finally {

        setLoading(false);

      }
    }

    checkAuthentication();

  }, []);


  useEffect(() => {

    function handleUnauthorized() {
      setUser(null);
    }

    window.addEventListener("traceforge:unauthorized", handleUnauthorized);

    return () => {
      window.removeEventListener("traceforge:unauthorized", handleUnauthorized);
    };

  }, []);


  // LOGIN

  async function login(email, password) {

    await loginUser(email, password);

    const currentUser = await getCurrentUser();

    setUser(currentUser);

    return currentUser;
  }


  // REGISTER

  async function register(userData) {

    return registerUser(userData);
  }


  // LOGOUT

  function logout() {

    if (getToken()) {
      apiRequest("/auth/logout", { method: "POST" }).catch(() => {});
    }

    logoutUser();

    setUser(null);
  }


  // CONTEXT VALUE

  const value = {

    user,

    loading,

    login,

    register,

    logout,

    isAuthenticated: Boolean(user),

  };


  return (

    <AuthContext.Provider value={value}>

      {children}

    </AuthContext.Provider>

  );

}


// CUSTOM AUTH HOOK

export function useAuth() {

  const context = useContext(AuthContext);

  if (!context) {

    throw new Error(
      "useAuth must be used inside AuthProvider"
    );

  }

  return context;
}