"""Local demo only. No external notification is sent."""


def notify(event):
    print(
        f"[DEMO] Possible fall | {event['video_id']} | ID {event['track_id']} | "
        f"{event['t_candidate']:.2f}s | drop={event['hip_drop_ratio']:.2f} | "
        f"angle={event['torso_angle_deg']:.1f} deg"
    )
