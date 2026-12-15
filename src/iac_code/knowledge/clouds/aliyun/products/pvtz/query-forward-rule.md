# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

规则已存在（栈外、其他栈或本栈先行创建），模板只需读取其属性（典型如取 `EndpointId` 供输出或引用）时用本数据源；官方定义将其定位为获取单个转发规则详情。只读，不创建不修改；规则不存在即查询失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；存量规则入栈的导入核实与保留保护见该专题“迁移与既有资源保护”。按环境/开关决定是否查询时，数据源与引用其结果的输出用同一条件；同一模板还要在“随栈新建”与“只读复用”之间二选一时，先做下文“选型与条件分支判定”（条件语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)与[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 依赖与输入

- `RuleId`（String）必填且是唯一查询条件，目标规则须已存在，schema 无其他过滤属性；以参数传入时存在性由调用方保证。
- `RefreshOptions`（String，可选）：栈更新时的刷新策略，官方有效值为 `Never`（默认值，不重新查询、保留原结果）与 `Always`（重新查询）；行为敏感时显式设置，未被要求时不补写默认值（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）。
- 查询本栈新建规则时：创建资源输出不含 `RuleId`、其 `Ref` 返回值未核实，先按创建专题“返回值与引用”确认再写引用。

## 输出与引用

`Fn::GetAtt` 输出与 `ALIYUN::PVTZ::Rule` 完全相同（八项），清单、示例与子字段边界见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“返回值与引用”（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）。`RuleId` 只是本数据源必填输入，不是输出，不能用 `Fn::GetAtt` 反取。

## 选型与条件分支判定

适用场景：同一模板按环境或开关选择“随栈新建 `ALIYUN::PVTZ::Rule`”或“只读复用本数据源”，下游资源与输出仍要引用端点、转发目标等属性。先按官方[Conditions 语法](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Fn::If 语法](https://help.aliyun.com/zh/ros/user-guide/function-if)核实写法，再逐项判定。

### 1. 固定分支与开关

- 新建分支：`ALIYUN::PVTZ::Rule`，五个必填输入和目标约束见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；若模板约定所有外部输入逐项参数化，单一合法取值的 `Type` 也不得因取值唯一而写字面量，规则见该专题“依赖与创建顺序”。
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
- `RuleId` 不能当输出取值；创建资源不输出它，数据源只把它作为必填输入。

### 4. 只读失败与重复声明

- 本数据源只读，不创建不修改；目标规则不存在即查询失败。它不能当存在性探测，也不能写成“查不到再新建”的兜底；需要存在性判断时在栈外用控制台/API 核实，或人工确认后切换到新建分支。
- 选择复用分支时，不得再为同一规则无条件声明 `ALIYUN::PVTZ::Rule`；同 VPC 转发域名唯一，重复新建会冲突。所有权或生命周期要切换时，按[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”的导入、替换或先建后切流程处理。

### 5. 交付前复核

- 枚举开关全部允许取值，逐值确认恰好一条分支条件为真。
- 逐个下游引用回读：属于同条件分支或包在 `Fn::If` 内；不残留对未命中分支的裸 `Ref`/`Fn::GetAtt`。
- 复用分支的 `RuleId` 在部署前已知且仍有效；复用模式执行时没有同一规则的新建资源。
- 输出读取实际返回属性（如 `EndpointId`），不用资源自身 `Ref` 代替。

## 易错边界

- 查询失败先确认规则确已存在且 ID 正确，再排查模板引用；不要因失败改猜字段或自动切换到新建。
- 栈更新后想拿最新状态需确认 `RefreshOptions` 刷新行为，沿用旧结果可能读到过期属性。
- 两分支共存先查条件组合，再查规则本身：条件漏值或重叠会表现为下游引用缺失、重复创建冲突或重复查询。
