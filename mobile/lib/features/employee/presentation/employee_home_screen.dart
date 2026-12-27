import 'package:flutter/material.dart';

import '../../../app/widgets/experience_widgets.dart';

class EmployeeHomeScreen extends StatelessWidget {
  const EmployeeHomeScreen({
    super.key,
    this.onWorkOrders,
    this.businessName,
    this.accountActions = const [],
  });
  final VoidCallback? onWorkOrders;
  final String? businessName;
  final List<Widget> accountActions;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('WashFlow'),
      automaticallyImplyLeading: false,
    ),
    body: ExperienceBody(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            ExperienceHero(
              eyebrow: 'Çalışan alanı',
              title: businessName ?? 'İş akışınız burada',
              description: 'Size atanan işleri görüntüleyin, sıradaki aşamayı başlatın ve çalışma durumunu güncel tutun.',
              icon: Icons.assignment_outlined,
              action: onWorkOrders == null
                  ? null
                  : FilledButton.icon(
                      onPressed: onWorkOrders,
                      icon: const Icon(Icons.arrow_forward),
                      label: const Text('Atanan işlerim'),
                    ),
            ),
            if (onWorkOrders == null)
              const ExperienceNotice(
                message: 'İş emri bağlantısı yapılandırılmamış.',
              ),
            const ExperienceSection(
              title: 'Çalışma akışı',
              description:
                  'Her aşamada yalnızca izin verilen sonraki işlem sunulur.',
            ),
            const ExperienceActionCard(
              title: 'Hazır → devam ediyor → tamamlandı',
              subtitle: 'Süre tahminini iş ayrıntısında takip edin. Sürenin dolması işi otomatik tamamlamaz.',
              icon: Icons.checklist,
              onTap: null,
            ),
            const ExperienceSection(title: 'Hesap işlemleri'),
            ...accountActions,
          ],
        ),
      ),
    ),
  );
}
