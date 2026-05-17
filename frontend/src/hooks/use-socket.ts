"use client";

import { useEffect, useState } from "react";
import { getSocket } from "@/lib/socket";
import type { Socket } from "socket.io-client";

export function useSocket(): Socket {
  const [socket] = useState(() => getSocket());

  useEffect(() => {
    if (!socket.connected) socket.connect();

    return () => {
      socket.disconnect();
    };
  }, [socket]);

  return socket;
}
