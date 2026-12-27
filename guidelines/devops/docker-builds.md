# Docker Builds

## Rules

- Choose the smallest build context that contains the required inputs. Keep local environment files, exported credentials, test dumps and unrelated build outputs out of it with the applicable ignore file. Check that a Compose service's context and Dockerfile point to the same intended inputs.
- Install from the project's lockfile where supported. Separate build tooling from the runtime stage and copy only the runtime artifacts. Run the final image under an unprivileged account when the application supports it, and grant write access only where the application needs it.
- Pin base images according to the project's update policy. Use a digest when exact image identity matters, and update that pin through a reviewed change so security fixes still reach the build.
- Pass private build credentials through a build secret or SSH mount. Keep them out of Dockerfile arguments, environment layers, copied files and build logs.
- Verify the image the release will actually run. Exercise its entry point as the configured user and confirm the expected artifact, health check and writable directories in a clean container.

## Review

Check what enters the build context, what is copied into the final stage, and what stays in cache or logs. Confirm the image build succeeds from a fresh checkout.

References [Docker build practices](https://docs.docker.com/build/building/best-practices/) and [build secrets](https://docs.docker.com/build/building/secrets/).
