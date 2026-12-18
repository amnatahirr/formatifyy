import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../models/admin_models.dart';
import '../../providers/auth_provider.dart';
import '../../services/admin_api_service.dart';
import '../../utils/responsive.dart';
import '../../widgets/admin/admin_ui.dart';
import '../../widgets/tr.dart';

/// Full-page semester promotion: search + department/semester filters,
/// per-student selection. Unchecked students are held back.
class PromoteSemesterScreen extends StatefulWidget {
  const PromoteSemesterScreen({super.key});

  @override
  State<PromoteSemesterScreen> createState() => _PromoteSemesterScreenState();
}

class _PromoteSemesterScreenState extends State<PromoteSemesterScreen> {
  final AdminApiService _api = AdminApiService();
  final TextEditingController _searchCtrl = TextEditingController();

  bool _loading = true;
  bool _submitting = false;
  String? _error;
  List<Map<String, dynamic>> _students = const [];
  List<DepartmentSummary> _departments = const [];

  final Set<int> _held = <int>{}; // students NOT to promote
  int? _deptFilter;
  int? _semFilter;
  String _query = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final userId = context.read<AuthProvider>().userId;
    if (userId == null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        _api.fetchPromoteStudents(userId),
        _api.fetchDepartments(userId),
      ]);
      if (!mounted) return;
      setState(() {
        _students = results[0] as List<Map<String, dynamic>>;
        _departments = results[1] as List<DepartmentSummary>;
        _held.clear();
      });
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  int _id(Map<String, dynamic> s) => s['id'] as int;

  List<Map<String, dynamic>> get _filtered {
    final q = _query.trim().toLowerCase();
    return _students.where((s) {
      if (_deptFilter != null && s['department_id'] != _deptFilter) return false;
      if (_semFilter != null && s['current_semester'] != _semFilter) return false;
      if (q.isEmpty) return true;
      return '${s['username']}'.toLowerCase().contains(q) ||
          '${s['registration_id'] ?? ''}'.toLowerCase().contains(q) ||
          '${s['email']}'.toLowerCase().contains(q) ||
          '${s['id']}'.contains(q);
    }).toList();
  }

  void _setSelection(Iterable<Map<String, dynamic>> list, bool selected) {
    setState(() {
      for (final s in list) {
        selected ? _held.remove(_id(s)) : _held.add(_id(s));
      }
    });
  }

  Future<void> _promote() async {
    final userId = context.read<AuthProvider>().userId;
    if (userId == null) return;
    final promoting = _students.length - _held.length;
    if (promoting == 0) {
      showAdminSnackBar(context, 'No students selected.', isError: true);
      return;
    }
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AdminColors.surface,
        title: const Tr('Confirm Promotion'),
        content: Text(
          '$promoting student(s) will be promoted to the next semester '
          '(Semester 8 students will graduate). ${_held.length} will be held back.\n\n'
          'This action cannot be undone.',
          style: const TextStyle(color: Colors.white),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Tr('Cancel')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Tr('Promote')),
        ],
      ),
    );
    if (ok != true) return;

    setState(() => _submitting = true);
    try {
      final r = await _api.promoteSemester(userId, excludeIds: _held.toList());
      if (!mounted) return;
      showAdminSnackBar(
        context,
        '${r['promoted']} promoted, ${r['graduated']} graduated, ${r['held_back']} held back.',
      );
      await _load();
    } catch (e) {
      if (mounted) showAdminSnackBar(context, e.toString(), isError: true);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  InputDecoration _dec(String hint, {IconData? icon}) => InputDecoration(
        hintText: hint,
        hintStyle: TextStyle(color: Colors.white.withOpacity(0.4)),
        prefixIcon: icon == null ? null : Icon(icon, size: 18, color: Colors.white54),
        filled: true,
        fillColor: AdminColors.inputFill,
        isDense: true,
        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AdminColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AdminColors.border),
        ),
      );

  Widget _dropdown<T>({
    required String hint,
    required T? value,
    required List<DropdownMenuItem<T?>> items,
    required ValueChanged<T?> onChanged,
  }) {
    return DropdownButtonFormField<T?>(
      value: value,
      isExpanded: true,
      dropdownColor: AdminColors.surface,
      style: const TextStyle(color: Colors.white, fontSize: 14),
      decoration: _dec(hint),
      items: items,
      onChanged: onChanged,
    );
  }

  Widget _filters() {
    final search = TextField(
      controller: _searchCtrl,
      style: const TextStyle(color: Colors.white),
      decoration: _dec('Search by name, registration ID, email or ID', icon: Icons.search_rounded).copyWith(
        suffixIcon: _query.isEmpty
            ? null
            : IconButton(
                icon: const Icon(Icons.close_rounded, size: 18),
                onPressed: () => setState(() {
                  _searchCtrl.clear();
                  _query = '';
                }),
              ),
      ),
      onChanged: (v) => setState(() => _query = v),
    );
    final dept = _dropdown<int>(
      hint: 'Department',
      value: _deptFilter,
      items: [
        const DropdownMenuItem<int?>(value: null, child: Text('All departments')),
        ..._departments.map((d) => DropdownMenuItem<int?>(value: d.id, child: Text(d.name))),
      ],
      onChanged: (v) => setState(() => _deptFilter = v),
    );
    final sem = _dropdown<int>(
      hint: 'Semester',
      value: _semFilter,
      items: [
        const DropdownMenuItem<int?>(value: null, child: Text('All semesters')),
        for (var i = 6; i <= 8; i++) DropdownMenuItem<int?>(value: i, child: Text('Semester $i')),
      ],
      onChanged: (v) => setState(() => _semFilter = v),
    );
    if (isCompact(context)) {
      return Column(children: [
        search,
        const SizedBox(height: 10),
        Row(children: [Expanded(child: dept), const SizedBox(width: 10), Expanded(child: sem)]),
      ]);
    }
    return Row(children: [
      Expanded(flex: 3, child: search),
      const SizedBox(width: 12),
      Expanded(flex: 2, child: dept),
      const SizedBox(width: 12),
      Expanded(flex: 2, child: sem),
    ]);
  }

  Widget _row(Map<String, dynamic> s) {
    final id = _id(s);
    final sem = s['current_semester'] as int;
    final dept = (s['department_name'] as String?) ?? '—';
    return CheckboxListTile(
      value: !_held.contains(id),
      activeColor: AdminColors.accent,
      controlAffinity: ListTileControlAffinity.leading,
      onChanged: (v) => _setSelection([s], v == true),
      title: Text('${s['username']}', style: const TextStyle(color: Colors.white)),
      subtitle: Text(
        '${(s['registration_id'] ?? '').toString().isEmpty ? 'No reg. ID' : s['registration_id']}'
        '  •  ${s['email']}  •  $dept',
        style: TextStyle(color: Colors.white.withOpacity(0.6), fontSize: 12),
      ),
      secondary: Wrap(spacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
        AdminPill(
          label: 'Sem $sem',
          color: AdminColors.primary,
        ),
        Icon(Icons.arrow_forward_rounded, size: 14, color: Colors.white.withOpacity(0.5)),
        AdminPill(
          label: sem >= 8 ? 'Graduate' : 'Sem ${sem + 1}',
          color: sem >= 8 ? AdminColors.success : AdminColors.accent,
        ),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final list = _filtered;
    final allShownSelected = list.isNotEmpty && list.every((s) => !_held.contains(_id(s)));
    final promoting = _students.length - _held.length;

    Widget body;
    if (_loading) {
      body = const AdminLoadingView();
    } else if (_error != null) {
      body = AdminErrorView(message: _error!, onRetry: _load);
    } else if (_students.isEmpty) {
      body = const Center(child: Tr('No active students found.'));
    } else {
      body = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Select the students to promote to the next semester. Uncheck a student to hold them back.',
            style: TextStyle(color: Colors.white.withOpacity(0.7), fontSize: 13),
          ),
          const SizedBox(height: 14),
          _filters(),
          const SizedBox(height: 10),
          Row(children: [
            Checkbox(
              value: allShownSelected,
              activeColor: AdminColors.accent,
              onChanged: list.isEmpty ? null : (v) => _setSelection(list, v == true),
            ),
            Text(
              'Select all shown (${list.length})',
              style: const TextStyle(color: Colors.white),
            ),
            const Spacer(),
            Text(
              '$promoting to promote • ${_held.length} on hold',
              style: TextStyle(color: Colors.white.withOpacity(0.7), fontSize: 13),
            ),
          ]),
          const Divider(color: AdminColors.border, height: 1),
          Expanded(
            child: list.isEmpty
                ? const Center(child: Tr('No students match the filters.'))
                : ListView.separated(
                    itemCount: list.length,
                    separatorBuilder: (_, __) => const Divider(color: AdminColors.border, height: 1),
                    itemBuilder: (_, i) => _row(list[i]),
                  ),
          ),
          const SizedBox(height: 10),
          const Text('This action cannot be undone.',
              style: TextStyle(color: Colors.redAccent, fontSize: 12)),
          const SizedBox(height: 8),
          Row(mainAxisAlignment: MainAxisAlignment.end, children: [
            TextButton(
              onPressed: _submitting ? null : () => Navigator.of(context).pop(),
              child: const Tr('Cancel'),
            ),
            const SizedBox(width: 8),
            ElevatedButton.icon(
              onPressed: _submitting ? null : _promote,
              icon: _submitting
                  ? const SizedBox(
                      width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.upgrade_rounded),
              label: Text('Promote ($promoting)'),
            ),
          ]),
        ],
      );
    }

    return AdminSubPage(
      title: 'Promote Semester',
      subtitle: 'Select students to promote',
      onRefresh: _load,
      child: Padding(
        padding: EdgeInsets.all(isCompact(context) ? 16 : 28),
        child: body,
      ),
    );
  }
}
