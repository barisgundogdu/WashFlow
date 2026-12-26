import 'package:flutter/material.dart';

import '../theme/washflow_theme.dart';

/// Shared presentation primitives for the customer and employee experiences.
/// They receive callbacks and display values; authorization remains in the caller.
class ExperienceBody extends StatelessWidget {
  const ExperienceBody({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => SafeArea(
    top: false,
    child: Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 720),
        child: child,
      ),
    ),
  );
}

class ExperienceHero extends StatelessWidget {
  const ExperienceHero({
    super.key,
    required this.eyebrow,
    required this.title,
    required this.description,
    required this.icon,
    this.action,
  });
  final String eyebrow, title, description;
  final IconData icon;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final type = Theme.of(context).textTheme;
    return Card(
      margin: EdgeInsets.zero,
      color: WashFlowTheme.ink,
      child: Padding(
        padding: const EdgeInsets.all(WashFlowSpacing.xl),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Icon(icon, color: WashFlowTheme.selected, size: 32),
            const SizedBox(height: 16),
            Text(
              eyebrow,
              style: type.labelLarge?.copyWith(color: WashFlowTheme.selected),
            ),
            const SizedBox(height: 8),
            Semantics(
              header: true,
              child: Text(
                title,
                style: type.headlineSmall?.copyWith(
                  color: Colors.white,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text(
              description,
              style: type.bodyLarge?.copyWith(color: Colors.white),
            ),
            if (action != null) ...[
              const SizedBox(height: 20),
              Theme(
                data: Theme.of(context).copyWith(
                  filledButtonTheme: FilledButtonThemeData(
                    style: FilledButton.styleFrom(
                      backgroundColor: WashFlowTheme.selected,
                      foregroundColor: WashFlowTheme.ink,
                      minimumSize: const Size(48, 56),
                      padding: const EdgeInsets.all(16),
                    ),
                  ),
                ),
                child: action!,
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class ExperienceSection extends StatelessWidget {
  const ExperienceSection({super.key, required this.title, this.description});
  final String title;
  final String? description;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 24, bottom: 12),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            title,
            style: Theme.of(context).textTheme.titleLarge
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
        ),
        if (description != null) ...[
          const SizedBox(height: 8),
          Text(
            description!,
            style: TextStyle(
              color: Theme.of(context).colorScheme.onSurfaceVariant,
            ),
          ),
        ],
      ],
    ),
  );
}

class ExperienceActionCard extends StatelessWidget {
  const ExperienceActionCard({
    super.key,
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.onTap,
  });
  final String title, subtitle;
  final IconData icon;
  final VoidCallback? onTap;
  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 12),
    clipBehavior: Clip.antiAlias,
    child: ListTile(
      contentPadding: const EdgeInsets.all(16),
      leading: Icon(icon, color: Theme.of(context).colorScheme.primary),
      title: Text(title, style: Theme.of(context).textTheme.titleMedium),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 6),
        child: Text(subtitle),
      ),
      trailing: onTap == null ? null : const Icon(Icons.chevron_right),
      onTap: onTap,
    ),
  );
}

class ExperienceNotice extends StatelessWidget {
  const ExperienceNotice({
    super.key,
    required this.message,
    this.error = false,
    this.icon = Icons.info_outline,
  });
  final String message;
  final bool error;
  final IconData icon;
  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Semantics(
      liveRegion: error,
      child: Card(
        margin: const EdgeInsets.symmetric(vertical: 12),
        color: error ? colors.errorContainer : colors.primaryContainer,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                icon,
                color: error
                    ? colors.onErrorContainer
                    : colors.onPrimaryContainer,
              ),
              const SizedBox(height: 8),
              Text(
                message,
                style: TextStyle(
                  color: error
                      ? colors.onErrorContainer
                      : colors.onPrimaryContainer,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class ExperienceStatus extends StatelessWidget {
  const ExperienceStatus({
    super.key,
    required this.label,
    this.warning = false,
  });
  final String label;
  final bool warning;
  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: warning ? colors.errorContainer : colors.primaryContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelLarge?.copyWith(
          color: warning ? colors.onErrorContainer : colors.onPrimaryContainer,
        ),
      ),
    );
  }
}
