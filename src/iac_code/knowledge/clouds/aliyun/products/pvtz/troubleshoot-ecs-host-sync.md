# 排查 ECS 主机名同步任务（ALIYUN::PVTZ::SyncEcsHost）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

由栈新增/维护主机名同步任务、按待同步地域列表把 ECS 主机名同步到指定内网 Zone 用本资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)）；非只读查询，不创建 Zone、不绑定 VPC、不配置转发规则。多地域账号归属不一致、输入/更新错误、扩容后范围不符、停启用或“校验通过但记录未生效”时读本页。Zone/VPC 关联与转发场景的专题见[入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)“核心选型”。

## 依赖与影响选型的约束

属性名、必填性、“允许更新”列与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)为准，完整约束查 `GetResourceType`：

- `ZoneId`（String）必填、**不允许更新**：用 `ZoneId` 而非 `ZoneName`。同栈创建 Zone 用 `Ref` 取 `ZoneId`，由 ROS 推导顺序。换 Zone 触及不可更新字段，先用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)核实是替换还是更新失败再选迁移路径；替换风险与保留保护见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“替换更新的风险与控制”。
- `Status`（String）必填、允许更新：官方取值仅 `ON`（开启）/`OFF`（关闭），是目标开关而非同步回执；停用/启用改 `OFF`/`ON`，不靠删建任务或换 Zone。
- `Regions`（List）必填、允许更新：待同步的地域信息列表，官方约束 1–500 项（`Length Min 1/Max 500`）。空列表低于 `Min 1`，不表示“保持不变”；参数化见下节。
- 列表项 `RegionId`（String）必填、允许更新；`UserId`（String）官方列为**可选**、允许更新，描述注明“地域归属的用户 ID，用于跨账号同步场景”。逐项判定见“按地域账号归属逐项判定 UserId”。
- **VPC 生效范围**：由 `ALIYUN::PVTZ::ZoneVpcBinder` 独立管理；[ECS 主机名生成内网解析记录](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)要求把内网权威域名关联到目标 ECS 所在 VPC 才生效，系统每隔 1 分钟读取所选地域 ECS 主机名并更新 DNS 记录。Zone 未绑定 VPC 时先确认生效范围再排查同步。
- **跨账号前置**：跨账号同步不止填 `UserId`。[跨账号同步 ECS 主机名](https://help.aliyun.com/zh/dns/pvtz-synchronization-of-ecs-hostnames-across-accounts)要求源账号（ECS 所属账号）配置 RAM 角色并授予 ECS 只读权限（`AliyunECSReadOnlyAccess`），信任策略的 `Service` 指向目标账号的 PrivateZone 服务（`<目标账号Uid>@pvtz.aliyuncs.com`），且目标账号已关联源账号。未满足先修关联与授权，不只改 `UserId`；角色名与完整步骤见该文档。

## 参数化输入与逐项绑定复核

外部输入逐项参数化时按本资源核对，必填性通则见[入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)“输入与输出约定”：

- 资源级必填仅 `ZoneId`/`Status`（String 参数）与 `Regions`（Json 参数，承载对象列表；压成字符串、单地域 ID 或标量会丢项内 `UserId`）；无整数属性、`EcsInstanceIds` 或资源级 `RegionId`/`UserId` 输入，不凭字段名补写。
- `RegionId`/`UserId` 仅在 `Regions` 项内：不单设资源级参数/属性，不整表共用 `UserId`，也不把项内可选 `UserId` 拆成带 `Default: null` 的独立参数（那只适用于资源级可选输入）；逐项判定见“按地域账号归属逐项判定 UserId”。
- **Json 参数只保证 JSON 结构**：项内字段名、类型与必填性由资源定义决定——`RegionId`/`UserId` 均为 String（UID 用字符串，勿写成数字），每项 `RegionId` 必填、项数 1–500；参数值须是地域对象列表本身，勿再包一层对象。
- `Status` 的 `AllowedValues` 按官方 `ON`/`OFF` 收敛，不臆造其他取值白名单；`NoEcho` 等附加字段按调用方明确要求写入，不臆加，也不替代逐项归属核对。
- **约束字段按参数类型适用**（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：`AllowedPattern` 只校验 String 输入（非 String 报错），`MinLength`/`MaxLength` 是 String 长度约束，`MaxValue`/`MinValue` 限 Number，`Confirm` 仅 String 且 `NoEcho: true` 可为 true；都校验不了 Json 参数的项数与项内必填。[官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)在 `Regions` 上写的 `MinLength: 1`/`MaxLength: 500` 不等于项数校验，项数以资源定义 `Length Min 1/Max 500` 为准；`AllowedPattern`/`Confirm` 勿照抄到 Json 参数。
- 逐个 `Ref` 回读：每个属性只引用自己的参数，`ZoneId` 不绑地域列表、`Regions` 不绑开关或 Zone ID；勿把 `ZoneVpcBinder` 的 `Vpcs`、`Rule` 的 `EndpointId`/`ForwardIp`/`ZoneName` 误作本资源输入。
- **元数据位置与字段范围**：[官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)给 `ZoneId` 参数写 `AssociationProperty: ZoneId`、给 `Regions` 写 `AssociationProperty: List[Parameters]` 并在其 `AssociationPropertyMetadata.Parameters` 内声明 `RegionId`（`Required: true`）、`UserId`（`Required: false`）。它们在 `Parameters` 下对应参数定义内（分组在模板级 `Metadata`），非资源属性、不改变必填性；调用方限定字段范围就不补写，未限定再按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)取舍 `Label`、分组等控制台字段。

## 按地域账号归属逐项判定 UserId

适用：同一任务的 `Regions` 同时含目标 Zone 所在账号与其他账号的地域。`UserId` 的“可选”只表示 schema 不强制每一项都填，**不能误读为跨账号项可省略，也不能反推所有项必填**。两字段均允许更新，`UserId` 是列表项内字段（见上节）。

1. **列全目标地域并回读现网分组**：写出目标 `Regions` 全量列表（1–500 项），逐项标注该地域待同步资源的归属账号，不凭地域名或历史参数猜测，勿只核对新增项。已有任务按 `ZoneId` 调 [DescribeSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask) 回读现网分组：官方返回示例中 `EcsRegions.EcsRegion` 按 `UserId` 分组并带 `RegionIds`，另有 `Regions` 地域列表（完整结构见该文档）；与目标列表逐项比对定位漏填或错配项。
2. **每项 `RegionId` 必填**：填该 ECS 所在地域 ID，不能用资源级 `RegionId` 或单个地域替代对象列表。
3. **跨账号项**：核对并填写该地域待同步资源归属账号的 `UserId`；目标 Zone 由资源级 `ZoneId` 指定，`UserId` 不是目标 Zone 账号，勿填当前操作账号或其他地域账号。
4. **同账号项**：不据此强制补 `UserId`；官方未把 `UserId` 列为所有项必填。显式填写仍核对该地域实际归属，误填他人账号 UID 会归属错配。

局部片段（占位符需替换，完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)）：

```json
"Regions": [
  {"RegionId": "<同账号地域 ID>"},
  {"RegionId": "<跨账号地域 ID>", "UserId": "<该地域归属用户 ID>"}
]
```

## 扩容或修改地域列表时的复核

`Regions` 与项内 `RegionId`/`UserId` 均允许更新，增删地域或改对应关系都属可更新范围。扩容或修改时逐项复核两者的对应关系：

- 新增地域：先判定账号归属，跨账号项补对应 `UserId`、同账号项不强制；核对新增后总项数仍在 1–500。
- 修改既有项：`RegionId` 或账号归属变化时复核该项 `UserId` 是否仍指向正确账号，避免“地域换了、`UserId` 没换”或把 A 地域的 `UserId` 配到 B 地域；保留项也核对。
- 移除地域：从目标列表去掉，不残留错配；空列表不是“保持不变”。
- 执行前用更改集按目标参数确认动作与预期一致；执行后核对栈事件，并按上述 `DescribeSyncEcsHostTask` 回读分组确认地域与 `UserId` 的对应关系，不臆断云端结果。

## 返回值与“同步成功”的边界

官方[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)“返回值 `Fn::GetAtt`”为**无**，未列任何输出属性：

- 不得虚构“同步成功”“任务 ID”“同步条数”等属性，也不得对未列出的属性写 `Fn::GetAtt`。
- 调用方要求输出直接 `Ref` 资源逻辑 ID 时按[Ref](https://help.aliyun.com/zh/ros/user-guide/ref)语法写，不擅自改成属性读取；该引用非已核实属性返回，也不证明云端同步成功。其 `Ref` 返回值未在已核实来源给出，需要属性级返回时查官方 schema 或 `GetResourceType`，不凭字段名推断。
- **模板校验通过、资源创建/更新成功、`Status=ON` 都不等于云端主机名已同步成功**；`Status=ON` 只表示任务目标为开启，同步是否生效须栈外核实。

## 常见故障与配置排查

按“先输入约束、再账号归属、再更新路径、最后云端结果”的顺序排查，不盲目重试或删建：

1. **输入参数/模板校验失败**：按“定义层（类型为 `ALIYUN::PVTZ::SyncEcsHost`、三属性各自的参数类型、`ON`/`OFF` 收敛、约束字段按类型适用）→值层（列表结构与项数、项内字段与归属）→绑定层（逐属性 `Ref`，不串用他资源输入）”顺序定位，先修模板再执行；各层约束见“参数化输入与逐项绑定复核”。三层均符合仍报错时用 `GetResourceType` 取本类型属性 schema（含项内字段）复核，不从 `Rule`/`ZoneVpcBinder` 的输入反推。
2. **跨账号地域未同步或范围不符**：按“按地域账号归属逐项判定 UserId”逐项核对并修正 `UserId`（可更新，同账号不强制补值），再查账号关联与 RAM 授权；勿把反复切换 `Status` 或删建任务当作已验证重试。确认地域选择、自动同步开关与 Zone/VPC 关联后，结合 1 分钟读取周期再验证解析。
3. **更新失败或换 Zone**：`Regions`、项内 `RegionId`/`UserId`、`Status` 允许更新，按目标值原地修正并用更改集确认；`ZoneId` 不允许更新，换 Zone 走迁移核实，不反复普通更新重试。停用/启用改 `Status`，开关不证明历史同步结果或当前云端状态。
4. **输出/引用错误**：官方未列 `Fn::GetAtt` 输出，勿引用不存在的同步结果属性；模板校验≠云端同步成功，按上文返回值边界核实。
5. **模板校验通过但云端未同步**：先确认栈执行成功与变更范围，再用上述 `DescribeSyncEcsHostTask` 按 `ZoneId` 查任务详情或看控制台自动同步配置，并核对 Zone 是否关联目标 ECS 所在 VPC。该 API 的 `Status`、`Success`、地域/用户分组是 API 字段，非 ROS `Fn::GetAtt` 输出。
6. **任务已开启但某 VPC 内解析不到**：Zone 在 VPC 内的生效范围由其 VPC 绑定决定，先核对绑定列表与地域（见[绑定 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)），勿误判为同步任务本身失败。

## 易错边界

- 勿套用 `ALIYUN::PVTZ::ZoneVpcBinder` 的“项内子字段不可更新”：本资源 `RegionId`/`UserId` 均允许更新，改对应关系按可更新字段处理；`ZoneId` 变化触及不可更新字段，按替换路径核实。
- “可选”不等于跨账号可省略、也不等于所有项必填；列表与项内两字段允许更新不等于 `ZoneId` 可更新或云端同步成功；扩容勿只改列表长度而漏逐项归属复核（判定见上文）。
- 角色名、信任策略与 API 返回结构以官方完整定义为准，不凭本页局部示例推断。
