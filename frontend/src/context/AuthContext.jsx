import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import posthog from "posthog-js";

import {
  getToken,
  getCurrentUser,
  loginUser,
  logoutUser,
  registerUser,
  apiRequest,
} from "../services/api";


const AuthContext = createContext(null);

const POSTHOG_ENABLED = Boolean(
  import.meta.env.VITE_POSTHOG_PROJECT_TOKEN &&
  import.meta.env.VITE_POSTHOG_HOST
);


// POSTHOG USER IDENTIFICATION

function identifyPostHogUser(user) {
  if (!POSTHOG_ENABLED || !user?.id) {
    return;
  }

  posthog.identify(String(user.id), {
  name: user.name,
  email: user.email,});
}


// POSTHOG IDENTITY RESET

function resetPostHogUser() {
  if (!POSTHOG_ENABLED) {
    return;
  }

  posthog.reset();
}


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

        identifyPostHogUser(currentUser);

      } catch {

        logoutUser();

        setUser(null);

        resetPostHogUser();

      } finally {

        setLoading(false);

      }
    }

    checkAuthentication();

  }, []);


  // HANDLE UNAUTHORIZED REQUESTS

  useEffect(() => {

    function handleUnauthorized() {

      setUser(null);

      resetPostHogUser();

    }

    window.addEventListener(
      "traceforge:unauthorized",
      handleUnauthorized
    );

    return () => {

      window.removeEventListener(
        "traceforge:unauthorized",
        handleUnauthorized
      );

    };

  }, []);


  // LOGIN

  async function login(email, password) {

    await loginUser(email, password);

    const currentUser = await getCurrentUser();

    setUser(currentUser);

    identifyPostHogUser(currentUser);

    if (POSTHOG_ENABLED) {

      posthog.capture("user_logged_in");

    }

    return currentUser;
  }


  // REGISTER

  async function register(userData) {

    const registeredUser = await registerUser(userData);

    identifyPostHogUser(registeredUser);

    if (POSTHOG_ENABLED) {

      posthog.capture("user_signed_up");

    }

    return registeredUser;
  }


  // LOGOUT

  function logout() {

    if (POSTHOG_ENABLED) {

      posthog.capture("user_logged_out");

    }

    if (getToken()) {

      apiRequest("/auth/logout", {
        method: "POST",
      }).catch(() => {});

    }

    logoutUser();

    setUser(null);

    resetPostHogUser();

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