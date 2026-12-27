import 'dart:async';

import 'package:flutter/material.dart';

import '../auth/domain/auth_service.dart';
import 'employees.dart';

class EmployeeScreen extends StatefulWidget {
  const EmployeeScreen({
    super.key,
    required this.service,
    required this.business,
    required this.isCurrent,
    required this.onAuthorizationFailure,
  });
  final EmployeeService service;
  final String business;
  final bool Function() isCurrent;
  final Future<void> Function(AuthError) onAuthorizationFailure;
  @override
  State<EmployeeScreen> createState() => _EmployeeScreenState();
}

class _EmployeeScreenState extends State<EmployeeScreen>
    with WidgetsBindingObserver {
  List<EmployeeMembership> employees = [];
  bool busy = false, ready = false;
  int page = 1;
  String? message;
  bool current() => mounted && widget.isCurrent();
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(load());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) unawaited(load());
  }

  Future<T?> value<T>(AuthResult<T> result) async {
    if (!current()) return null;
    if (result case AuthSuccess<T>(:final value)) return value;
    final error = (result as AuthFailure<T>).error;
    if (error.code == AuthErrorCode.unauthenticated ||
        error.code == AuthErrorCode.forbidden) {
      await widget.onAuthorizationFailure(error);
    }
    if (current()) setState(() => message = employeeErrorMessage(error));
    return null;
  }

  Future<void> load() async {
    if (!current() || busy) return;
    setState(() {
      busy = true;
      ready = false;
      employees = [];
      message = null;
    });
    final result = await value(
      await widget.service.list(widget.business, page),
    );
    if (current()) {
      setState(() {
        busy = false;
        ready = result != null;
        employees = result ?? [];
      });
    }
  }

  Future<void> confirmDeactivation(EmployeeMembership employee) async {
    if (!current() || busy || employee.revokedAt != null || employee.owner) {
      return;
    }
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Çalışanı devre dışı bırak?'),
        content: Text(
          '${employee.name} bu işletmeye erişemeyecek ve yeni işlere atanamayacak. Geçmiş kayıtlar korunur. Mevcut işler varsa işlem engellenir.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Vazgeç'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Onayla'),
          ),
        ],
      ),
    );
    if (confirmed != true || !current() || busy) return;
    setState(() {
      busy = true;
      message = null;
    });
    final result = await value(
      await widget.service.deactivate(widget.business, employee),
    );
    if (!current()) return;
    setState(() {
      busy = false;
      if (result != null) {
        employees = [
          for (final row in employees)
            if (row.id == result.id) result else row,
        ];
        message = 'Çalışan devre dışı bırakıldı. Geçmiş kayıtlar korundu.';
      }
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Çalışan yönetimi')),
    body: !widget.isCurrent()
        ? const SizedBox.shrink()
        : ListView(
            padding: const EdgeInsets.all(16),
            children: [
              const Text(
                'Devre dışı bırakma randevuları iptal etmez, taşımaz veya başka çalışana atamaz.',
              ),
              if (busy) const LinearProgressIndicator(),
              if (message != null)
                Semantics(liveRegion: true, child: Text(message!)),
              TextButton(
                onPressed: busy ? null : load,
                child: const Text('Yenile'),
              ),
              if (ready && employees.isEmpty)
                const Text('Bu sayfada çalışan yok.'),
              for (final employee in employees)
                Card(
                  child: ListTile(
                    title: Text(employee.name),
                    subtitle: Text(
                      employee.revokedAt != null
                          ? 'Devre dışı'
                          : employee.owner
                          ? 'İşletme sahibi — korumalı üyelik'
                          : 'Aktif',
                    ),
                    trailing: employee.revokedAt != null || employee.owner
                        ? null
                        : IconButton(
                            tooltip: 'Devre dışı bırak',
                            onPressed: busy
                                ? null
                                : () => confirmDeactivation(employee),
                            icon: const Icon(Icons.person_off_outlined),
                          ),
                  ),
                ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  TextButton(
                    onPressed: busy || page == 1
                        ? null
                        : () {
                            page--;
                            unawaited(load());
                          },
                    child: const Text('Önceki'),
                  ),
                  Text('Sayfa $page'),
                  TextButton(
                    onPressed: busy || !ready || employees.length < 20
                        ? null
                        : () {
                            page++;
                            unawaited(load());
                          },
                    child: const Text('Sonraki'),
                  ),
                ],
              ),
            ],
          ),
  );
}
