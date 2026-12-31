import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Login } from "./Login";

it("switches to the registration form", () => {
  render(<Login onLogin={() => {}} />);
  fireEvent.click(screen.getByText("Create a new account"));
  expect(screen.getByText("Name")).toBeTruthy();
});
