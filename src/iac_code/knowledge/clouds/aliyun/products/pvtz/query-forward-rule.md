# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

规则已存在（栈外、其他栈或本栈先行创建），模板只需读取其属性（典型如取 `EndpointId` 供输出或引用）时用本数据源；官方定义将其定位为获取单个转发规则详情。只读，不创建不修改；规则不存在即查询失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；存量规则入栈的导入核实与保留保护见该专题“迁移与既有资源保护”。按环境/开关决定是否查询时，数据源与引用其结果的输出用同一条件；同一模板还要在“随栈新建”与“只读复用”之间二选一时，先做下文“选型与条件分支判定”（条件语法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 依赖与输入

- `RuleId`（String）必填、允许更新，且是唯一查询条件，目标规则须已存在，schema 无其他过滤属性；以参数传入时存在性由调用方保证。改 `RuleId` 是切换查询目标（须先确认新目标存在），不是刷新同一规则的详情，与下文刷新判定是两回事。
- `RefreshOptions`（String，可选、允许更新）：栈更新时的刷新策略，官方有效值为 `Never`（默认值，栈更新时从不刷新数据源资源）与 `Always`（栈更新时始终刷新数据源资源）；选择依据、设置位置与更新后核对见下文“栈更新时的详情刷新判定”（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）。
- 勿照搬创建资源输入：本数据源 `Properties` 只有 `RuleId`、`RefreshOptions`；`EndpointId`/`ForwardIp`/`RuleName`/`Type`/`ZoneName` 是 `ALIYUN::PVTZ::Rule` 的必填输入、在这里只是返回属性，写入 `Properties` 不构成查询条件。逐项核对 `Ref` 与下游 `Fn::GetAtt`。
- 查询本栈新建规则时：创建资源输出不含 `RuleId`、其 `Ref` 返回值未核实，先按创建专题“返回值与引用”确认再写引用。

## 输出与引用

`Fn::GetAtt` 八项输出与 `ALIYUN::PVTZ::Rule` 完全相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）。只读复用直接按本清单取值，不用输入参数或资源自身 `Ref` 顶替。`RuleId` 只是本数据源必填输入，不是输出，不能用 `Fn::GetAtt` 反取；`Ref` 返回值与 `Vpcs`/`ForwardIp` 子字段结构未在已核实来源给出，需要时查官方 schema 或 `GetResourceType`，不凭字段名推断。

## 选型与条件分支判定

适用场景：同一模板按环境或开关选择“随栈新建 `ALIYUN::PVTZ::Rule`”或“只读复用本数据源”，下游资源与输出仍要引用端点、转发目标等属性。逐项判定前先核实官方条件与函数写法（见下文各步所引 Conditions、Fn::If 语法）。

### 1. 固定分支与开关

- 新建分支：`ALIYUN::PVTZ::Rule`，五个必填输入、目标约束与逐项参数化时的 `Type` 写法见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“依赖与创建顺序”“配置判断”。
- 复用分支：`DATASOURCE::PVTZ::Rule`，`RuleId` 必填且为唯一查询条件，目标规则须在栈执行前真实存在。
- 分支开关参数只承担选择职责，取值收敛在参数 `AllowedValues`；不提供 `Default` 可迫使部署方显式选择。`create`/`reuse` 只是常见示例，参数名与取值按具体模板要求命名。
- 两个分支资源分别用 `Condition` 字段绑定各自条件；只条件化下游输出不能阻止未命中分支的资源创建或查询。

### 2. 条件互斥且覆盖全部取值

- 官方[Conditions 语法](https://help.aliyun.com/zh/ros/user-guide/conditions)：`Conditions` 是模板顶层节；每个条件由 `Fn::And`、`Fn::Or`、`Fn::Not` 或 `Fn::Equals` 定义，可引用其他条件、参数或映射，条件名不能重复；条件通过资源或输出的 `Condition` 字段关联，也可在 `Resources`/`Outputs` 属性值中用 `Fn::If` 引用。`Fn::If`、参数 `Ref` 等函数可在条件内引用，但不能作为条件的最外层函数。
- 两值开关常见写法：`CreateRule` 用 `Fn::Equals` 比较开关与 `create`；`ReuseRule` 用 `Fn::Not` 包裹 `CreateRule`，或用 `Fn::Equals` 比较 `reuse`。若两条都用 `Fn::Equals`，参数 `AllowedValues` 只包含这两个取值，才能互斥且无遗漏；用 `Fn::Not` 反转单一创建条件时，复用分支覆盖其余允许值，仍须逐值复核边界。
- 环境值较多时，用 `Fn::Or` 归组走新建的取值、`Fn::Not` 该组得到复用分支，或逐值枚举；官方示例提供函数写法，覆盖率仍须按本模板参数允许值自查。
- 判定标准：每个允许取值（含 `Default`）必须恰好命中一条分支。两条同真是重复声明，新建与查询都会执行，同 VPC 转发域名重复新建还会冲突；一条都不为真则下游没有可引用的来源。

### 3. 下游统一取值，不引用未命中分支

- 官方[Fn::If 语法](https://help.aliyun.com/zh/ros/user-guide/function-if)：`{"Fn::If": ["condition_name", "value_if_true", "value_if_false"]}`，第一个元素是 `Conditions` 中的条件名；该函数可用于 `Resources` 与 `Outputs` 属性值。
- 两分支同名属性取值片段（`ForwardRule`、`ExistingRule` 仅为示例逻辑 ID）：

  ```json
  {"Fn::If": ["CreateRule",
    {"Fn::GetAtt": ["ForwardRule", "EndpointId"]},
    {"Fn::GetAtt": ["ExistingRule", "EndpointId"]}]}
  ```

- 两类资源返回同名八项属性（见“输出与引用”），`EndpointId`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName` 等可逐属性用 `Fn::If` 选择。两种模式都会存在的下游资源用该写法；只在某一模式存在的下游资源或输出，绑定该分支同一 `Condition`。不要直接引用未命中分支：条件为假的资源未创建，裸 `Ref`/`Fn::GetAtt` 无从解析。

### 4. 只读失败与重复声明

- 查询失败不是存在性探测，也不能写成“查不到再新建”的兜底；需要存在性判断时在栈外用控制台/API 核实，或人工确认后切换到新建分支。
- 选择复用分支时，不得再为同一规则无条件声明 `ALIYUN::PVTZ::Rule`；同 VPC 转发域名唯一，重复新建会冲突。所有权或生命周期要切换时，按[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”的导入、替换或先建后切流程处理。

### 5. 交付前复核

复核：每个允许值恰好命中一支（第 2 步）；下游用同条件或 `Fn::If`，不裸引用未命中分支（第 3 步）；复用支无同一规则的新建资源且 `RuleId` 已知有效（第 4 步）；输出取实际返回属性，不用自身 `Ref`（见“输出与引用”）；刷新按“栈更新时的详情刷新判定”落定。

## 栈更新时的详情刷新判定

适用：复用分支已确定、`RuleId` 不变，对存量栈执行更新，而目标规则可能已在栈外（控制台、API 或其他栈）被改（换端点、改转发目标、增删 VPC 等）。数据源只读，不同步也不回滚栈外改动；`RuleId` 不变只说明查询目标不变，不说明详情不变。本判定只取决于本次更新要不要采用现网详情，与模板是否使用条件分支无关。

### 1. 两种取值在栈更新时的行为

官方[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)写明 `RefreshOptions` 可选、允许更新：

- 缺省即 `Never`（默认值）：“更新堆栈时，从不刷新数据源资源”，栈更新不重新查询，`Fn::GetAtt` 与引用它的输出沿用上一次读到的详情。
- `Always`：“更新堆栈时，始终刷新数据源资源”，每次栈更新都重新读取当前规则详情。
- 取值按“栈更新时”定义，与 `RuleId` 是否变化无关：ID 不变、仅栈外配置变了，默认仍返回旧快照。两者只决定读取时机，不创建、不修改规则。

### 2. 选择依据

- **显式选 `Always`**：本次更新要让下游引用或输出采用最新详情——把端点或转发目标传给下游资源、据输出决定是否切换流量、需确认现网关联 VPC 与目标 IP 仍符合预期。旧快照会改变本次决策时，显式写 `Always`，不依赖默认值。
- **才留默认 `Never`**：有意沿用上次读取结果，例如要求输出在多次更新间保持稳定、不愿栈外漂移牵动下游取值，或本次更新只改与该规则详情无关的资源、下游决策不读取端点/转发目标/VPC。此时结果只是历史快照：判断当前配置要在栈外用控制台或转发规则查询接口核实（[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)），不能拿旧输出证明“当前配置未变”。省略该属性即默认 `Never`，只在需要改变栈更新读取时机时才显式写入。
- **代价与风险**：`Always` 每次更新都执行只读查询，规则已删除或 ID 失效时查询失败，它不是存在性兜底；输出随栈外变化而变时，引用它的下游资源可能连带更新，先用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览影响范围。刷新只重读不改规则：`Always` 不撤销栈外改动也不修复配置，变更规则本身按[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)的更新/迁移路径。

### 3. 设置位置

- 写在 `DATASOURCE::PVTZ::Rule` 资源的 `Properties` 内、与 `RuleId` 同级，局部片段：`"RefreshOptions": "Always"`。`ALIYUN::PVTZ::Rule` 的属性清单未列此项，不要写到创建资源上，它也不是返回属性。
- 外部输入逐项参数化时用 String 参数经 `Ref` 传入，参数 `AllowedValues` 收敛到官方完整枚举 `Always`、`Never`。
- 该属性允许更新，可在本次更新中由 `Never` 改为 `Always`；官方只定义“更新堆栈时”的读取时机，本次是否已重读以执行后的返回值为准（第 4 步）。只条件化输出而不改数据源属性，不会改变刷新行为。

### 4. 更新后核对项

逐项回读实际返回属性，与栈外实际配置（以控制台转发规则详情为准，[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)）比对，确认是当前配置而非旧快照：

- `EndpointId`、`EndpointName`：是否仍指向预期出站终端节点。
- `ForwardIp`：转发目标 IP 与端口是否为当前目标。
- `Vpcs`：关联 VPC 是否覆盖预期生效范围。
- `ZoneName`、`Type`、`RuleName`：是否仍是预期的那条转发规则；`CreateTime` 可辅助确认规则未被重建。

逐子字段比对 `Vpcs`/`ForwardIp` 时按上文“输出与引用”查官方 schema 或 `GetResourceType`，不凭字段名推断。核对时同时看栈输出与栈事件：值仍是旧值，先确认本次更新确已执行且 `Always` 落在数据源 `Properties`、未被参数或条件覆盖，再排查引用是否取自其他分支或资源，最后核对栈外规则；不靠改 `RuleId` 或重复新建来“刷新”。选 `Never` 时输出仍是上次读取值，要最新详情改 `Always` 再更新一次。

## 易错边界

- 查询失败先确认规则确已存在且 ID 正确，再排查模板引用；不要因失败改猜字段或自动切换到新建。
- `RuleId` 不变不代表详情不变：栈更新后下游仍是旧值，先看 `RefreshOptions` 是否停留在默认 `Never`，再按“栈更新时的详情刷新判定”取舍，不要误判为查询失败。
- 两分支共存先查条件组合，再查规则本身：条件漏值或重叠会表现为下游引用缺失、重复创建冲突或重复查询。
