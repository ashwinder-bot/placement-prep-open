import { Component, type ReactNode } from "react";
import { ErrorBox } from "./ui";

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed
      ? <ErrorBox message="This page hit an error. Your saved data is safe." retry={() => window.location.reload()} />
      : this.props.children;
  }
}
