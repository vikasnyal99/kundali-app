import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kundli_milan/shell.dart';
import 'package:kundli_milan/theme.dart';

void main() {
  Motion.ambient = false;
  final home = Uri.parse('https://kundaliapi.zivantaai.com/');

  test('app pages stay in the WebView; signed PDF links leave it', () {
    expect(
      isAppLink(Uri.parse('https://kundaliapi.zivantaai.com/#/'), home),
      isTrue,
    );
    expect(isAppLink(Uri.parse('about:blank'), home), isTrue);
    expect(
      isAppLink(Uri.parse('http://kundaliapi.zivantaai.com/'), home),
      isFalse,
    );
    expect(
      isAppLink(
        Uri.parse(
          'https://kundali-milan.s3.ap-south-1.amazonaws.com/r.pdf?X-Amz=1',
        ),
        home,
      ),
      isFalse,
    );
    expect(
      isAppLink(
        Uri.parse('http://localhost:9999/'),
        Uri.parse('http://localhost:8100/'),
      ),
      isFalse,
    );
  });

  test(
    'hand-over script stores a JSON string the web app SharedPreferences can read',
    () {
      final script = handoffScript({
        'session': "a'b\"c</script>",
        'locale': 'hi',
        'onboarded': true,
      });
      final literal = RegExp(
        r"setItem\('flutter\.kundli_handoff', (.*)\);location",
      ).firstMatch(script)!.group(1)!;
      // localStorage holds jsonEncode(value); the value is itself the JSON payload.
      final stored = jsonDecode(literal) as String;
      expect(jsonDecode(jsonDecode(stored) as String), {
        'session': "a'b\"c</script>",
        'locale': 'hi',
        'onboarded': true,
      });
      expect(script, endsWith("location.replace('./');"));
    },
  );

  testWidgets('splash shows the scene in the remembered language', (
    tester,
  ) async {
    final controller = AnimationController(
      vsync: const TestVSync(),
      duration: const Duration(seconds: 1),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Splash(intro: controller, waiting: true, locale: 'hi'),
      ),
    );
    controller.value = 1;
    await tester.pump();
    expect(
      tester
          .widgetList<Image>(find.byType(Image))
          .map((i) => (i.image as AssetImage).assetName),
      containsAll([
        'assets/images/splash_bg.webp',
        'assets/images/mandala.webp',
      ]),
    );
    expect(find.text('कुंडलीमिलान'), findsOneWidget);
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    controller.dispose();
  });

  testWidgets('offline screen offers retry in both languages', (tester) async {
    var retried = 0;
    await tester.pumpWidget(
      MaterialApp(home: Offline(onRetry: () => retried++)),
    );
    expect(find.text('इंटरनेट कनेक्शन नहीं है'), findsOneWidget);
    await tester.tap(find.text('Retry · फिर प्रयास करें'));
    expect(retried, 1);
  });
}
