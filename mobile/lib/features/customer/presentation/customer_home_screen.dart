import 'package:flutter/material.dart';

import '../../../app/widgets/experience_widgets.dart';

class CustomerHomeScreen extends StatelessWidget {
  const CustomerHomeScreen({
    super.key,
    this.onVehicles,
    this.onBookings,
    this.accountActions = const [],
  });
  final VoidCallback? onVehicles, onBookings;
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
              eyebrow: 'Müşteri alanı',
              title: 'Aracınıza zaman ayırın',
              description: 'İşletmeleri keşfedin, aracınıza uygun hizmetleri karşılaştırın ve uygun bir saate randevu alın.',
              icon: Icons.local_car_wash_outlined,
              action: onBookings == null
                  ? null
                  : FilledButton.icon(
                      onPressed: onBookings,
                      icon: const Icon(Icons.calendar_month_outlined),
                      label: const Text(
                        'Randevularım ve işletmeler',
                        textAlign: TextAlign.center,
                      ),
                    ),
            ),
            const ExperienceSection(title: 'Size özel işlemler'),
            if (onVehicles != null)
              ExperienceActionCard(
                title: 'Araçlarım',
                subtitle:
                    'Kendi araçlarınızı ekleyin ve araç bilgilerinizi yönetin.',
                icon: Icons.directions_car_outlined,
                onTap: onVehicles,
              ),
            const ExperienceNotice(
              message: 'Randevularım bölümünde yaklaşan ve geçmiş randevularınızı görebilir, işletmenin izin verdiği süre içinde iptal veya erteleme yapabilirsiniz.',
              icon: Icons.event_available_outlined,
            ),
            const ExperienceSection(title: 'Hesap işlemleri'),
            ...accountActions,
          ],
        ),
      ),
    ),
  );
}
