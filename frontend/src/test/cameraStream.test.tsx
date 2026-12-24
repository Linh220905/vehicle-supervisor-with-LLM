import { fireEvent, render, screen } from "@testing-library/react";
import CameraStream from "../components/CameraStream";

describe("CameraStream", () => {
  it("recovers when the stream mode becomes known after a failed live attempt", () => {
    // Arrange: before /api/health answers, the page renders the live MJPEG stream, which fails for a viewer
    const { rerender, container } = render(<CameraStream cameraId="cam_1" staticMode={false} />);
    fireEvent.error(screen.getByAltText("Camera"));
    expect(screen.getByText("Không nhận được hình từ camera.")).toBeInTheDocument();

    // Act: health arrives, the server is in static (pre-rendered video) mode
    rerender(<CameraStream cameraId="cam_1" staticMode />);

    // Assert: the pre-rendered video is shown instead of the stale error
    expect(screen.queryByText("Không nhận được hình từ camera.")).toBeNull();
    const video = container.querySelector("video");
    expect(video?.getAttribute("src")).toContain("/api/cameras/cam_1/video");
  });

  it("keeps showing the error while the mode does not change", () => {
    const { rerender } = render(<CameraStream cameraId="cam_1" staticMode={false} />);
    fireEvent.error(screen.getByAltText("Camera"));

    rerender(<CameraStream cameraId="cam_1" staticMode={false} />);

    expect(screen.getByText("Không nhận được hình từ camera.")).toBeInTheDocument();
  });
});
