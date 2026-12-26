package uk.cbudgets.cbudgets_mobile

import android.os.Bundle
import android.view.WindowManager
import io.flutter.embedding.android.FlutterFragmentActivity

class MainActivity : FlutterFragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Prevent screenshots, screen recording, and task-switcher previews of financial data.
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }
}
