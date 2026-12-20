# 同步 ECS 主机名生成内网解析记录（ALIYUN::PVTZ::SyncEcsHost）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。本页只处理主机名同步；先按“快速查阅路径”直达。若只需配置结论，读完“快速查阅路径”即可，后续各节仅补充原因与边界。

## 快速查阅路径（按决策先后）

按 1→8 顺序核对：先定是否建任务与域名/VPC 前提，再核字段与清单，后核开关、更新换绑、跨账号、输出与存量迁移；结论随行，节号直达。

1. **选手工记录还是同步任务**：自动维护多地域 ECS 主机名→本资源；固定记录、非主机名目标或需精确控制单条记录→手工；“流水线/上游交付”只是参数来源与启用时机，不新增流水线类资源（第 1 节）。
2. **域名是否已关联目标 VPC**：`ZoneId` 必填、不可更新、须绑定既有域名；生效范围靠域名 VPC 关联，本资源无 VPC 输入（第 2 节）。
3. **必填项与 `Regions` 清单准入**：顶层仅 `ZoneId`/`Status`/`Regions` 必填；参数 `ZoneId`/`Status` 用 String、`Regions` 用 Json 整体传入；`Regions` 1–500 项、每项必含 `RegionId`；不用空清单表达未启用（第 3 节）。
4. **开关三态与条件挂载**：`Status` 仅 `ON`/`OFF` 且须显式写入；条件不命中不建任务（≠`OFF`），资源与引用它的输出挂同一 `Condition`；暂停保留配置用 `OFF`。参数元数据按入口“关键约束”写入：必填用无 `Default` 表达，`Required`/`AllowedValues`/`NoEcho` 只按点名，`ON`/`OFF` 枚举不构成点名。单条件开关至此可定稿，转发规则双分支才需条件化专题（第 4 节）。
5. **更新与换绑**：`Status`/`Regions` 与项内 `RegionId`/`UserId` 可原地更新；`ZoneId` 不可更新，换绑须替换；暂停≠替换≠移除（第 5 节）。
6. **跨账号前提**：先完成账号关联与 RAM 角色，再写 `Regions[].UserId`（第 6 节）。
7. **输出与报错**：无 `Fn::GetAtt` 输出，引用资源自身用 `Ref` 逻辑 ID；输入问题先回第 1–6 步（第 7 节）。
8. **存量任务纳管、换绑或移出栈**：更新/替换判定见第 5 节；现网已有任务的 `Retain`、导入支持与更改集确认见[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)。补全草稿或改引用/条件属模板编写，不是存量迁移。

## 1. 选手工记录还是同步任务

`ALIYUN::PVTZ::SyncEcsHost` 用于新增主机名同步任务：把所选地域 ECS 实例的主机名维护成目标内网域名下的解析记录，供 VPC 内按主机名互访（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)、[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)）。

- 多地域 ECS 需按内网主机名互访、实例随伸缩替换变化、记录须自动跟随主机名时，选本资源。
- 记录值固定、目标不是 ECS 主机名（自定义 IP、其他资源），或需精确控制单条记录内容与生命周期时，选手工解析记录。同步任务只覆盖主机名记录，其他记录仍走记录管理，资源类型查官方目录或 `GetResourceType`。
- 转发外部 DNS 属 `ALIYUN::PVTZ::Rule`（见入口）；本资源不做转发，输入与输出互不通用。
- 条件只控制是否创建任务，任务自身仍必须写 `Status`；“流水线/上游交付”只是参数来源或启用时机，不新增部署流水线类资源。

## 2. 域名与 VPC 生效范围前提

- `ZoneId`（String）必填且不允许更新，任务必须绑定既有内网域名；经参数传入时存在性由调用方保证，同栈先建域名时用 `Ref` 引用其 ID 推导顺序，换绑见第 5 节。
- 本资源没有 VPC 绑定输入，建任务不会自动把域名关联到 ECS 所在 VPC；解析生效取决于域名已有 VPC 关联，多地域同步不替代它（[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)）。

## 3. 必填项与地域清单准入

- 顶层可写属性仅 `ZoneId`、`Status`、`Regions`，均必填，创建时全部显式写入。
- 可写属性名是 `Regions`，没有 `EcsRegions`；[查询](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask)响应示例含 `EcsRegions`（按用户分组）与 `Regions`（地域列表），更新请求用 `Region`，须映射回 ROS `Regions[].RegionId/UserId`，勿照搬 API 字段名或按控制台文案推断。
- `Regions` 为 1–500 项对象列表，保持对象列表结构，不传空数组、字符串、单个对象或把子字段提升到顶层；每项必含 `RegionId`（String，必填、允许更新）。`UserId`（String，可选、允许更新）仅跨账号填远端账号用户 ID，不替代 `RegionId` 或当业务开关。常见示例（同账号单地域；完整定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)）：`"Regions": [{"RegionId": "cn-hangzhou"}]`。
- 空清单、超 500 项、项内缺 `RegionId` 不合法；条件命中或 `Status` 为 `ON` 不放宽准入。不用空清单表达未启用：不建任务用 `Condition` 不命中，暂停保留配置用 `Status: OFF`；清单合法不代表跨账号生效。

## 4. 开关三态与条件挂载

- **任务 `ON`**：任务存在且开启，按 `Regions` 所选地域维护主机名记录；产品侧开启后每隔 1 分钟自动读取并更新 DNS 记录，默认覆盖所选地域全部 ECS 主机名，可在控制台移除不使用的主机（[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)）。同步周期与逐主机剔除属产品/控制台行为，ROS 资源无可写输入；生效仍取决于域名 VPC 关联、地域项与跨账号授权。
- **任务 `OFF`**：任务实体与配置仍在，同步关闭、不再按 `ON` 语义更新记录，恢复把 `Status` 更新为 `ON`。关闭后已生成记录的保留、清理还是可解析性，资源定义、产品指南与任务 API 均未明确；先用 `DescribeSyncEcsHostTask` 确认任务 `Status`/`Regions`，再用 `DescribeZoneRecords`（`Tag` 取值 `ecs`）比较变更前后，仍无官方语义按未确认处理，勿据此设计清理流程。
- **条件不命中不建任务**：任务实体与同步配置都不存在，也不产生属性输出；栈更新中条件由真变假按可能移除资源与任务处理（官方未明确该场景的删除结论），先按[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)核实 `DeletionPolicy: Retain` 与更改集。删除任务对存量记录的影响同样未核实，按 `OFF` 的核对入口确认；条件不命中也不等于关闭栈外已有任务，纳管既有任务见迁移专题。
- **选型含义**：暂停保留配置用 `OFF`（原地更新），环境不引入用 `Condition` 不创建资源，两者都勿指望自动清理记录。
- 单条件开关至此可定稿；[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)仅面向转发规则“随栈新建/只读复用”二选一。
- 任务挂条件时，引用它的输出挂同一 `Condition`，避免未命中分支引用未创建资源；不要套用转发规则双分支的 `Fn::If` 合并范式，本资源没有属性可合并。
- `Status` 为 String，必填、允许更新，取值只有 `ON`/`OFF`，开关切换是原地更新。参数元数据按入口“关键约束”写入：必填用无 `Default` 表达，`Required`/`AllowedValues`/`NoEcho` 只按调用方点名；从 `ON`/`OFF` 推导取值白名单属于多写，多写与漏写同为输入不符（[ROS Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 5. 更新、换绑与迁移保护

- `Status`（`ON`/`OFF`）、`Regions` 与项内 `RegionId`、`UserId` 均允许更新；开关切换、增减地域或改用户标识都是原地更新既有任务（修改更新，物理 ID 不变），不另建，更新后按新清单或开关同步。
- `ZoneId` 不允许更新，不能原地改绑其他域名；按新任务（新 `ZoneId`）创建并替换/删除旧任务，记录去留先按第 4 节核对。
- **暂停≠替换≠移除**：暂停用 `Status: OFF`（保留任务与配置）；换绑 `ZoneId` 是替换；移除模板或条件翻假是移除（可能删任务）。纳管/换绑/移出栈的存量保护（`Retain`、更改集确认、导入支持）见[迁移专题](knowledge://clouds/aliyun/products/pvtz/migrate-sync-task.md)。
- **改模板≠迁移**：改属性引用的输入参数或把资源与输出改挂到另一已声明条件只是改模板；影响看改后取值与条件真假：`Status`/`Regions` 变值是原地更新，`ZoneId` 变值仍是替换，条件由真变假按可能移除处理。未部署草稿无现网任务，改类型/引用/条件不必设 `Retain` 或更改集。
- 新增地域仍依赖域名已有 VPC 生效范围，跨账号新增地域的远端账号授权先就绪；空清单、超限、缺 `RegionId` 属提交前结构错误，修正清单后再提交，勿原样重试。

## 6. 跨账号同步前提

跨账号指把 ECS 归属账号（远端）的主机名同步到 Zone 归属账号（本账号）的域名下。按[跨账号同步ECS主机名](https://help.aliyun.com/zh/dns/pvtz-synchronization-of-ecs-hostnames-across-accounts)：①本账号先关联远端账号，账号关联按跨账号关联VPC完成；②远端账号配置 RAM 角色，附加 `AliyunECSReadOnlyAccess`，并把信任策略 `Service` 由 `ecs.aliyuncs.com` 改为本账号的 `Uid@pvtz.aliyuncs.com`，未配置则无法同步。ROS 只写 `Regions[].UserId`，不创建 RAM 角色或账号关联；前提未就绪勿改 `UserId` 试探；角色命名与其余控制台步骤以该说明为准。

## 7. 输出边界与报错核对

- 官方“返回值”为无：输出与下游资源不得写 `Fn::GetAtt` 取 `ZoneId`、`Status`、`Regions`，也不要臆造任务 ID 等属性名。
- 引用资源自身用 `Ref` 逻辑 ID（[ROS Ref](https://help.aliyun.com/zh/ros/user-guide/ref)）；调用方要求输出直接引用该资源时，不要改成 `Ref` 参数或套用转发规则 `Fn::GetAtt`。`Ref` 返回值官方资源页未列出，勿当作域名 ID 或任务 ID；下游需要域名、地域或开关时引用原始参数、同栈域名资源或条件参数本身。
- 输入不符时，先按“快速查阅路径”第 1–6 步核对，另确认 `Status` 独立绑定、`UserId` 只在跨账号地域项出现、环境/业务开关参数只决定条件；再核对参数命名与字段多写/漏写，最后核对下游引用是否误用另一资源输入。
- 类型或输出报错时，区分创建资源与只读查询：本资源无 `Fn::GetAtt` 输出，转发规则的八项输出见入口“关键约束”，勿把另一资源输入/输出混用到同步任务。

## 官方资料

- [ALIYUN::PVTZ::SyncEcsHost 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)：用途、必填与可更新列、`Regions` 约束、`ON`/`OFF`、无返回值；示例入口。
- [ECS主机名生成内网解析记录](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)：同步周期、默认覆盖、控制台移除、域名关联 VPC；未说明关闭后记录去留。
- [跨账号同步ECS主机名](https://help.aliyun.com/zh/dns/pvtz-synchronization-of-ecs-hostnames-across-accounts)：账号关联与 RAM 角色、信任策略前提。
- [DescribeSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask) / [DescribeZoneRecords](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describezonerecords)：任务现状与主机名记录（`Tag=ecs`）核对；未说明 OFF/删除的记录去留。
- [UpdateSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updatesyncecshosttask)：更新请求用 `Region`；勿据此改 ROS `Regions`。
