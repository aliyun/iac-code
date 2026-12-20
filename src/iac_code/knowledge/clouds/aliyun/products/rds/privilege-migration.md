# 迁移授权配置并保护既有授权

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。四项必填输入、`Ref` 输出与「改权限/改绑定」分流见主入口「账号与数据库授权」；本页只写迁移期的源/目标分离、既有授权处置与前后核对。 [AccountPrivilege 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 何时采用与前提

- **适用**：源 RDS 实例的账号授权配置要迁到另一个实例，目标账号与数据库已存在（由控制台、其他栈或其他流程维护），目标库上可能已有本栈之外的授权。只在目标侧新建授权、或只改本栈已有绑定的权限值时，读 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md) 即可。
- **不适用**：仅改写或交付模板草稿（解析资源类型、按调用方接参数与条件、保留既有字段）不是授权配置迁移，按主入口「账号与数据库授权」完成即可，不必套用本页分流。
- **源与目标分开绑定**：源实例 ID 与目标实例 ID 是两个独立绑定，各自用调用方明确给出的参数或对应只读查询的返回值，不共用一个参数、输出或逻辑 ID；源端查询返回只用于确定迁移范围与核对，不作目标绑定。
- **目标对象先存在**：授权资源只授权，不建账号也不建库。绑定前核实账号名、库名确已存在且属于目标 `DBInstanceId`；缺失的库或账号先用 `ALIYUN::RDS::Database`、`ALIYUN::RDS::Account` 创建，不用授权资源「补齐」对象，也不为「导入」补建同名 Database/Account；缺失库与同名既有库的核实分流见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account)
- **范围**：本页只处理授权配置迁移；数据搬迁、业务切换与源实例处置按官方流程与 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) 决策。

## 源端只读核对，不在源端写授权

- 用 `DATASOURCE::RDS::Databases` 绑定源实例 ID，读 `Databases` 逐库记录库名、字符集、状态与 `Accounts` 权限线索，形成「账号×库×权限」迁移基线；`Accounts` 官方类型为 `Map`，键结构在摘录中未给出，引用前按官方返回定义核对，不推断。输入、筛选与刷新见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)
- `ALIYUN::RDS::AccountPrivilege` 是授权动作：把它指向源实例会在源端执行授权变更，不是读取或导出授权；本资源无 `Fn::GetAtt`，读不回任何授权结果。迁移核对完成前源端授权保持原状，降权与撤权都不在源端顺手做。
- 需要最新清单时设 `RefreshOptions: Always` 并更新资源栈重查，不沿用默认 `Never` 的旧结果做迁移判断。
- 任务含源实例处置、释放保护、计费、灾备或状态锁定时，先按 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md) 决定是否加实例级查询；库级清单不能推断实例级结论。

## 目标侧现状怎么查（只读，不动既有授权）

- **各查各的实例**：`DATASOURCE::RDS::Databases` 的 `DBInstanceId` 是必填单值 `String`，一个数据源只查一个实例。源端基线与目标现状各声明一个数据源，分别绑定源、目标实例 ID，不共用同一数据源、参数或输出，也不拿源端清单判目标侧有没有授权。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)
- **读对返回**：判目标已有授权读 `Databases` 逐库条目的 `Accounts`（`Map`，键结构按官方返回定义核对，约束同上节），`DBNames` 只有库名，不含账号与权限。数据源只读，不创建、不改权限，用它核实栈外授权不会改动这些授权。
- **归属查不出来**：数据源只说明云上现在有没有这条授权，不说明由谁管理；是否本栈管理只对照本栈模板与栈资源清单判定，读不到归属就按栈外处置。
- **复核与改指**：迁移后复核把目标侧数据源设 `RefreshOptions: Always` 并更新栈重读。改 `DBInstanceId` 是允许的输入更新（只换查询目标，不动云上对象），但把源端数据源改指目标会丢失源端基线；两侧都要留证据时保留两个声明。输入、筛选与刷新细则见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。复核仍为空先按该专题区分跳过、筛选、刷新后重查，不另建同类数据源或改用授权资源查询。

## 目标侧三类授权分流

先按「实例 ID + 账号名 + 库名」确定一条授权，再按两个维度判定，**归属先于权限级别差异**：先看它是否由本栈 `ALIYUN::RDS::AccountPrivilege` 资源管理（对照本栈模板与栈资源清单中的对应资源及其绑定值；账号名、库名相同不能证明归本栈管理），再看目标是否已存在该授权（只读核对）。三类处置不可互相替代。

| 目标侧现状 | 判据 | 处置 |
| --- | --- | --- |
| 缺失授权 | 目标账号对该库尚无任何授权，且本栈没有对应声明 | 新建 `ALIYUN::RDS::AccountPrivilege` 绑定目标既有账号与库；权限值按目标引擎与存储形态重选；只绑既有对象不加 `DependsOn` |
| 同栈已有绑定 | 本栈授权资源管理同一「实例 + 账号 + 库」，绑定值一致 | 只更新 `AccountPrivilege`（唯一允许更新项），多库逐位置配对，不改三项绑定；需改绑按 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md) 的更换绑定分支处理 |
| 栈外既有授权 | 目标已有该账号对该库的授权（级别与期望不同也算），但本栈没有对应资源，由其他栈或流程维护 | 先核实归属、维护方、当前权限值与业务影响，默认保持不动；确需变更走官方授权路径并复核，不推断可导入、可接管，也不为「统一管理」而撤权 |

- 判「缺失」以目标侧只读查询为准，不能只凭清单里没出现该账号：先按 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md) 排除查询被跳过、筛选过窄与旧结果未刷新，再决定新建绑定，必要时经控制台复核。「缺失授权」以账号与库均已存在且属目标实例为前提，对象缺失先按上文创建或核实归属，不用授权资源补齐。
- 「缺失」指该绑定不存在，不是权限级别不等于期望值：目标已有栈外授权但级别不符时仍走栈外分支，先核实归属与业务影响，不新建重复声明去「纠正」级别。
- 权限值不照抄源端：源与目标引擎不同，或 PostgreSQL 存储形态不同时，按目标分支重选；多库迁移逐条核对 `DBName` 与 `AccountPrivilege` 两列的数量与顺序，选值与配对细则见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。
- 同栈同时新建库与账号时才在 Database 资源上写 `DependsOn` 指向 Account，位置与方向见「为数据库账号授权」；只绑既有对象不加。
- 同一绑定不要在多个栈或流程里重复声明管理；归属不清时先核实，不新增重复声明去「覆盖」既有授权——重复授权对已有权限的影响官方定义未写明。

## 不能推断的结论

- **声明不等于导入或接管**：写一条授权是执行授权动作，不是把既有授权读回模板，也不代表栈外授权已归本栈管理。纳管既有资源须走 ROS 资源导入流程：导入与更改集结合使用，待导入资源必须设置 `DeletionPolicy`，官方建议设为 `Retain` 以防误删；导入纳入的是既有资源及其配置，不代替权限变更。可导入类型以官方清单为准，未列出或未核实前按栈外既有授权处置，不默认支持。 [资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6) · [支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import) · [AccountPrivilege 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
- **移除声明不等于撤权**：模板里没有某条授权，不证明云上无该权限；栈外授权不归本栈管理，不假定栈操作会变更它。删除栈内授权资源的云端后果按 ROS 栈更新语义与该资源官方定义核实，不据模板增删推断。确需撤权是独立变更：先确认业务影响，再经控制台或 RDS 官方账号权限接口执行，撤销范围与引擎、实例状态限制按官方说明核实，不在本页推断。
- **改绑不等于原地切换**：`DBInstanceId`、`DBName`、`AccountName` 均不允许更新，改任一项都是更换绑定对象；跨实例迁移按目标侧新建绑定处置，不推断替换、重建、权限中断范围或云端结果。
- **只读信息不等于授权已落地**：`Accounts` 线索、模板声明与 `Ref` 输出都不证明目标权限已生效、业务可用或迁移完成。

## 迁移前后核对项

迁移前：

1. 源、目标实例 ID 分别明确绑定，参数名与下游引用不串用，不误用另一资源的输入。
2. 源端只读清单已记录（库名、字符集、状态、`Accounts` 线索），需要时已刷新。
3. 目标账号与库存在且归属目标实例；缺失的先建。
4. 目标现状已由绑定目标实例的只读查询核对（与源端查询分开声明）；每条待迁授权已归入三类之一，栈外授权的归属与维护方已核实。
5. 权限值按目标引擎与存储形态选定，多库两列等量、逐位置对齐。
6. 授权资源与消费其 `Ref` 的输出同处一个有效分支。

迁移后：

7. 重查目标实际权限：绑定目标实例的数据源设 `RefreshOptions: Always` 并更新栈后重读，或经控制台复核，不用声明或输出代替复核。
8. 源端授权未被改写：迁移期没有在源实例上执行授权或撤权。
9. 栈外既有授权未被覆盖或撤销；确需变更的按官方路径执行并记录结果。
10. 源实例能否释放另按 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) 决策；输出引用分流：授权资源自身用 `Ref`，数据源返回用 `Fn::GetAtt`，不混用。

## 易错边界

- 把 `ALIYUN::RDS::AccountPrivilege` 当查询或导出资源，或指向源实例「读授权」。
- 把改实例、库名、账号当原地切换，或把栈外既有授权当可导入、可接管，或因级别不符就按「缺失」新建覆盖。
- 先撤源端授权再迁移，用源端查询返回作目标绑定，用源端清单判目标侧「缺失」，或把源端数据源改指目标后丢失源端基线。
- 直接照抄源端权限值，或只核对多库列表的第一个值。
- 为「补齐依赖」虚构同栈 Database/Account，或反写 `DependsOn` 方向。
- 把移除声明当撤权，或用默认不刷新的旧清单做迁移后核对。
- 报输入参数或返回属性错误时，按 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md) 的排查顺序核对调用方明确绑定、参数命名与下游引用，并分清创建型资源与只读数据源各自支持的返回集合。
