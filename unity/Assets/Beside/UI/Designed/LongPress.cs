using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Beside.UI.Designed
{
    /// <summary>
    /// A long press (<see cref="Seconds"/>) on a button runs onLong (the 상호작용 buttons show what they do) and the
    /// click that follows the release is swallowed: the button's click handler asks <see cref="Consume"/> first.
    /// A short press clicks as usual.
    /// </summary>
    public sealed class LongPress : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
    {
        public const float Seconds = 0.5f;

        Action onLong;
        float downAt = -1f;
        bool fired;

        public static LongPress Add(Button button, Action onLong)
        {
            var lp = button.gameObject.AddComponent<LongPress>();
            lp.onLong = onLong;
            return lp;
        }

        /// <summary>True once when the click that just came ends a long press (the caller then skips its action).</summary>
        public static bool Consume(Button button)
        {
            var lp = button != null ? button.GetComponent<LongPress>() : null;
            if (lp == null || !lp.fired) return false;
            lp.fired = false;
            return true;
        }

        public void OnPointerDown(PointerEventData e) { downAt = Time.unscaledTime; fired = false; }
        public void OnPointerUp(PointerEventData e) => downAt = -1f;
        public void OnPointerExit(PointerEventData e) => downAt = -1f;

        void Update()
        {
            if (downAt < 0f || fired || Time.unscaledTime - downAt < Seconds) return;
            fired = true;
            downAt = -1f;
            onLong?.Invoke();
        }
    }
}
