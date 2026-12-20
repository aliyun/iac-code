# 关联内网域名与 VPC 列表（ALIYUN::PVTZ::ZoneVpcBinder）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。本页处理新建栈按环境条件决定是否把内网域名关联到一组 VPC 的条件启用、输入层级与输出边界；转发规则与主机名同步的既有结论不变。

## 何时采用

`ALIYUN::PVTZ::ZoneVpcBinder` 用于绑定或解绑内网域名（Zone）与专有网络列表，维护该域名的解析生效范围（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)）。它不创建域名或 VPC，也不配置转发规则、主机名同步任务。

- **选本资源**：域名要在一组 VPC 内可解析，且这组关联要随资源栈维护；新建栈按环境条件决定是否建立关联时，用它加单分支条件。
- **不是转发规则输入**：`ALIYUN::PVTZ::Rule` 的 `Vpcs` 只是输出，不接受 VPC 列表作为可写输入；把 VPC 列表写进转发规则或其数据源会被判为不支持的属性。本资源绑定的是 Zone 与 VPC，不是转发规则与 VPC；规则侧生效范围对应的编排资源仍未核实，按[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“依赖与创建顺序”处理。
- **不是主机名同步**：`ALIYUN::PVTZ::SyncEcsHost` 没有 VPC 绑定输入，建同步任务不会自动把域名关联到 ECS 所在 VPC；生效范围仍靠域名已有的 VPC 关联（见[主机名同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)）。
- **只读查询既有转发规则**用 `DATASOURCE::PVTZ::Rule`（见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)），与本资源无关。

## 依赖与前提

1. **目标域名先存在**：`ZoneId` 绑定既有内网域名，经参数传入时存在性由调用方保证；同栈先建域名时用 `Ref` 引用其 ID 推导顺序（域名资源类型查官方资源目录）。官方中文属性表把 `ZoneId` 描述写作“可用区ID”，英文定义为 Zone Id；按资源用途应理解为内网域名（Zone）ID，不是 ECS 可用区。
2. **VPC 先存在且地域匹配**：`Vpcs` 每项的 `VpcId`、`RegionId` 指向已有专有网络及其实际所在地域；经参数传入时存在性与地域匹配由调用方保证。`RegionId` 不是环境名，也不能用域名 ID 或端点 ID 代替。跨账号关联 VPC 的产品侧前提本资源页未说明，需要时查产品操作指南的关联 VPC/生效范围设置或 PVTZ 官方 API 目录，不在此推断。
3. **关联不等于网络连通或转发**：本资源只设置 PrivateZone 的解析生效范围；VPC 互通、出站终端节点、外部 DNS 目标属于其他能力。
4. **与同步任务同栈时的顺序**：主机名同步要在目标 VPC 内生效，依赖该域名已关联对应 VPC。有取值关系时用 `Ref`/`Fn::GetAtt` 推导顺序；只需先后顺序时用 `DependsOn`（[官方 Resources](https://help.aliyun.com/zh/ros/user-guide/resources) 允许依赖 `Condition` 为假的资源）。同步任务不得硬引用未命中分支的关联资源输出。

## 输入层级与列表约束

可写输入只有 `Properties` 下同级的 `ZoneId` 与 `Vpcs`：

- `ZoneId`（String）必填、不允许更新；更换绑定域名不能原地改，按另建/替换评估。
- `Vpcs`（List）必填、允许更新，最多 10 项；schema 长度下限为 0，并说明留空会解绑该 Zone 已绑定的全部 VPC。必填指属性须写入，列表可为空；条件命中也不会把空列表变成关联，目标是建立关联时列表必须非空。
- `Vpcs[]` 每项是对象，`VpcId`（String）与 `RegionId`（String）均必填、不允许更新，且必须在同一列表项内成对出现。只给 VPC ID、漏地域、写成单个对象或压成字符串都不符合定义；超出 10 项要减少关联或另行设计。列表本身允许更新、项内字段不允许更新：调整关联按增减列表项表达，不要期望原地改写某项的 `VpcId`/`RegionId`。

常见输入层级示例（参数名与取值均为示意，完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)）：

```json
"Properties": {
  "ZoneId": {"Ref": "TargetZoneId"},
  "Vpcs": [{"VpcId": "vpc-example", "RegionId": "cn-hangzhou"}]
}
```

经 Json 参数整体传入 `Vpcs` 时保持对象列表结构，不要压成字符串、写成单个对象，或把 `VpcId`/`RegionId` 提升为顶层属性。`ZoneId` 用 String 参数。参数命名服从调用方约定，不改变资源属性名与层级；业务开关参数只决定条件，不替代 `ZoneId`/`Vpcs`。必填用无 `Default` 表达，`Required` 不参与校验；`NoEcho`、`AllowedValues` 只按调用方明确要求与[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)处理，资源属性约束不自动等于参数元数据。

## 条件启用（新建栈单分支）

- 按环境决定是否引入关联时，用一个条件参数派生条件（`Fn::Equals` 等，见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)），资源挂 `Condition`，引用其结果的输出挂同一 `Condition`（[ROS Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）。条件为真才创建关联对象；**条件未命中不创建关联对象**，也不产生该资源的属性输出。
- 条件只决定是否创建，不豁免资源自身约束：命中时仍须满足上述输入层级与列表约束。环境/业务开关参数只决定条件，不替代 `ZoneId`，也不能当作 VPC 列表。
- 引用该资源的输出若不挂同一条件，会在未命中分支引用未创建资源而失败。本场景只有一个分支，没有可合并的另一分支，直接 `Fn::GetAtt` 即可；转发规则“新建/复用”二选一的双分支 `Fn::If` 合并见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)，不要直接套到本资源——两资源输出属性不同。
- 下游是否可省略要分开判断：下游可随关联一起不创建时，给下游挂同一 `Condition`；下游必须无条件存在且该属性必填时，只能提供不依赖未创建资源的真实回退值，不能用 `ALIYUN::NoValue` 省略必填属性，也不能硬引用未命中分支（[官方 Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)）。
- **三种情形不要混淆**：条件未命中＝本栈不创建关联对象；显式空 `Vpcs`＝解绑该域名已绑定的全部 VPC；栈更新中条件由真变假＝删除本栈管理的关联资源，它对既有绑定关系的清理影响未在已核实来源中说明，按官方资源定义或 API 核实，不假定等同于空列表解绑。

常见局部片段（逻辑 ID、条件名与参数名均为示意）：

```json
"ZoneBinder": {"Type": "ALIYUN::PVTZ::ZoneVpcBinder", "Condition": "AttachVpcs",
  "Properties": {"ZoneId": {"Ref": "ZoneIdParam"}, "Vpcs": {"Ref": "VpcsParam"}}}
```

输出读取资源返回的域名 ID，并与资源挂同一条件：

```json
"BoundZone": {"Condition": "AttachVpcs", "Value": {"Fn::GetAtt": ["ZoneBinder", "ZoneId"]}}
```

## 输出与下游引用边界

- `Fn::GetAtt` **只返回 `ZoneId`（域名 ID）与 `Vpcs`（已绑定的 VPC）**。没有 `RuleId`、`RuleName`、`EndpointId`、`ZoneName`、`VpcId` 等属性，不要套用转发规则的八项输出，也不要臆造绑定任务 ID。
- 下游资源与输出只引用这两项。需要地域、单个 VPC ID 或环境开关时，引用原始参数、同栈 VPC/域名资源或条件参数本身；`Vpcs` 的子字段层级官方摘录未列出，引用前查官方 schema，不凭字段名推断，输入项的 `VpcId`/`RegionId` 层级不自动等于输出结构。
- 需要属性值时用 `Fn::GetAtt` 指向资源逻辑 ID 与属性名，不用输入参数替代资源返回值；`Ref` 的具体返回值官方资源页未列出，不要当作域名 ID 或绑定 ID 使用（[ROS Ref](https://help.aliyun.com/zh/ros/user-guide/ref)）。

## 更新、解绑与易错边界

- **`Vpcs` 允许更新**：增删关联通过更新列表实现，仍受 10 项上限约束；`ZoneId` 与项内 `VpcId`、`RegionId` 官方标注不允许更新，改动按另建/替换评估。
- **条件由真变假或删除资源**：资源被删除，对栈外已有绑定关系的影响官方资源页未明确说明，按未确认处理；先用产品控制台的域名关联 VPC 列表或 PVTZ 官方 API 目录核对现状，再决定清理动作，不要假定“删除即解绑”或“删除即保留”。
- **输入报错核对顺序**：先确认类型没写成 `ALIYUN::PVTZ::Rule` 或 `DATASOURCE::PVTZ::Rule`；再核对 `ZoneId` 绑定目标域名（不是开关参数）、`Vpcs` 是对象列表且每项 `VpcId`+`RegionId` 齐全、项数不超过 10；再核对参数命名、类型与必填性；最后核对下游引用是否误用另一资源输入（如把 `RuleId`、`RefreshOptions` 写进本资源，或把 VPC 列表写进转发规则）。
- **条件相关失败先查挂载**：先确认资源与引用其结果的输出挂同一条件；未命中时让输出随条件省略，不硬引用未创建资源。命中后再按输入报错顺序核对 `ZoneId`/`Vpcs`，最后确认下游只引用本资源公开的 `ZoneId`/`Vpcs`。
- **类型或输出报错**：区分创建资源与只读查询——本资源输出仅两项，规则两类资源的八项输出见入口“关键约束”，`SyncEcsHost` 无 `Fn::GetAtt` 输出，三者互不通用。
- **关联未生效**：先查条件是否命中、资源是否创建，再查 `ZoneId` 与 VPC 列表、地域是否正确，最后核对域名实际关联状态；不要靠改转发规则修复域名的 VPC 关联。
- 已核实字段直接采用；未覆盖的子字段、`Ref` 返回值与其他 PVTZ 资源查官方资源定义或 `GetResourceType`。可运行示例见官方资源页“示例”及其链接的组合示例（创建 PrivateZone、添加解析记录、绑定/解绑 VPC）。

## 官方资料

- [ALIYUN::PVTZ::ZoneVpcBinder 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)：用途、必填与允许更新列、`Vpcs` 最多 10 项、项内 `VpcId`/`RegionId`、返回值 `ZoneId`/`Vpcs`、示例与组合示例入口。
- [资源定义属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder#concept-jld-wdy-dhb)：`Vpcs` 留空解绑全部已绑定 VPC、长度上限 10。
- [ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[ROS Resources（Condition）](https://help.aliyun.com/zh/ros/user-guide/resources)、[ROS Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[ROS Ref](https://help.aliyun.com/zh/ros/user-guide/ref)：条件定义与挂载、`Condition` 为真才创建、`Fn::If` 取值顺序与 `ALIYUN::NoValue`、`Ref` 语义。
- [ROS Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)：参数必填性、类型与元数据边界。
