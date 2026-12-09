# Afterglow

Afterglow is an adults-only Android book discovery app for erotic romance and
other erotica. Readers can describe a story, choose multiple genre and trope
chips, add custom tags, and optionally search by author. A small API service
searches Google Books and Open Library, then asks OpenRouter to rank those real
catalog results against the reader's preferences.

Each result links to its catalog record and searches on Amazon, Barnes & Noble,
Bookshop.org, Google Play Books, Kobo, Apple Books, ThriftBooks, and AbeBooks.
A PDF download link appears only when Google Books confirms that a PDF is
available. The app does not link to unauthorized copies.

## Deploy the API to Render

1. Push this project to a GitHub repository.
2. In Render, choose **New → Blueprint**, connect the repository, and apply the
   settings in `render.yaml`.
3. Enter your OpenRouter key when Render requests `OPENROUTER_API_KEY`, then
   deploy the service.
4. Open `https://<service-name>.onrender.com/health`. A working API returns
   `{"status":"ok"}`.

The Blueprint uses Render's free instance, which may spin down after inactivity;
the first request after that can take longer. Upgrade the service if you need it
to stay continuously available. Set usage limits for your OpenRouter key: the
recommendation endpoint is public, and requests can incur model usage.
The configured model is currently `google/gemma-4-31b-it:free`; free model
availability and request limits are controlled by OpenRouter and may change.

## Build an APK for your deployed API

```sh
./gradlew :app:assembleDebug -PAPI_BASE_URL=https://<service-name>.onrender.com
```

Replace the URL with the HTTPS URL Render assigned to your service. The APK is
created at `app/build/outputs/apk/debug/app-debug.apk`. The API key stays in
Render and is not included in the APK. Rebuild the APK if the API URL changes.

## Run the Android app

Open the project root in Android Studio and run the `app` configuration on an
emulator. The debug default points to `http://10.0.2.2:8000`, which reaches the
host machine from the standard Android emulator. To build for a deployed service,
pass its HTTPS URL using `-PAPI_BASE_URL` as shown above.

The app requires users to confirm they are 18 or older before searching.
Configure a production HTTPS endpoint before distributing the app.

## Test the API

```sh
cd backend
python -m unittest discover -s tests
```
