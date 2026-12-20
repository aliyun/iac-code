# 按环境条件在新建与复用转发规则间二选一

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

同一模板要按环境（如生产只读取既有规则、测试随栈维护转发配置）在“随栈新建转发规则”（`ALIYUN::PVTZ::Rule`）与“只读复用既有转发规则”（`DATASOURCE::PVTZ::Rule`）之间二选一、每次部署只命中一个分支时，用本页的互斥条件与 `Fn::If` 合并引用。始终新建或始终复用时不必引入条件，直接按[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)或[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)处理；只有单一分支需要条件开关时，资源与引用其结果的输出挂同一 `Condition` 即可（见主入口“核心选型”）。静态的新建/复用判断、端点依赖与各自必填项见主入口，本页只补双分支的条件编排与下游引用。官方[创建或复用已有资源用例](https://help.aliyun.com/zh/ros/use-cases/configure-parameter-associations-and-conditions-to-create-resources)给出同一范式：模式参数 + 条件 + `Fn::If`。

## 互斥条件与分支挂载

- 用一个模式参数派生两个互斥条件，参数用 `AllowedValues` 限定为两个分支取值。条件由 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not` 定义，条件名唯一、可引用其他条件，因此也可只定义一个条件、另一个用 `Fn::Not` 取反（[官方 Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)）。常见示例（参数名、取值、条件名与逻辑 ID 均为示意）：

  ```json
  "Conditions": {
    "CreateRule": {"Fn::Equals": [{"Ref": "RuleMode"}, "create"]},
    "ReuseRule": {"Fn::Equals": [{"Ref": "RuleMode"}, "reuse"]}
  }
  ```

- 创建资源挂 `CreateRule`、数据源挂 `ReuseRule`：资源的 `Condition` 为真才创建或查询（[官方 Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）。**两个分支都必须挂条件**——创建资源留成无条件，复用环境也会再建一条规则；数据源留成无条件，新建环境会去查询未必存在的既有规则而失败。两条件不互斥或都不命中，则会同时创建与查询，或两分支都落空。
- 条件只决定走哪个分支，不豁免资源自身约束：新建分支仍须写齐五个必填属性并遵守不可更新项（见创建专题）；复用分支仍只写 `RuleId`（必填、指向既有规则 ID）与可选 `RefreshOptions`，不要用 `EndpointId` 等输出属性反推数据源输入，也不要用模式开关参数代替 `RuleId`（绑定要求见主入口“关键约束”）。
- 两分支的外部输入都要准备：无 `Default` 的参数在创建栈时须传值，必填性的表达方式见主入口“关键约束”。复用分支要在栈更新时重读规则现状，按查询专题“刷新语义”设置 `RefreshOptions`；条件本身不触发重查。

## 下游引用与输出跟随分支

- 两类资源的 `Fn::GetAtt` 返回同一组八项属性（官方资源定义已核实，完整列表见主入口“关键约束”），因此可在两分支的同名属性间合并。
- 下游资源属性与 `Outputs` 都用 `Fn::If`，条件与资源所挂为同一个：三个元素依次是条件名（`Conditions` 中已声明的名称）、条件为真时的值、为假时的值，`Resources` 与 `Outputs` 的属性值均支持（[官方 Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)）。下游资源属性局部片段（属性名与逻辑 ID 示意，如取规则的 `ZoneName`）：

  ```json
  "ZoneName": {"Fn::If": ["CreateRule",
    {"Fn::GetAtt": ["NewRule", "ZoneName"]},
    {"Fn::GetAtt": ["ExistingRule", "ZoneName"]}]}
  ```

  Outputs 局部片段（同一条件、同名属性，输出名不随分支变）：

  ```json
  "EndpointId": {"Value": {"Fn::If": ["CreateRule",
    {"Fn::GetAtt": ["NewRule", "EndpointId"]},
    {"Fn::GetAtt": ["ExistingRule", "EndpointId"]}]}}
  ```

- `ZoneName`、`ForwardIp`、`Vpcs` 等照此成对替换属性名，两分支必须用同一属性名。属性名以官方返回值列表为准；`ForwardIp`、`Vpcs` 的子字段层级查官方 schema，不凭字段名推断。`RuleId` 只是数据源输入，不是任一资源的输出，不能写进 `Fn::GetAtt`。
- **不得硬引用未命中分支的资源**：条件为假时该资源不存在，直接 `Ref`/`Fn::GetAtt` 单一分支会在条件未命中时部署失败。`Fn::If` 用了与资源不同的条件，选中的分支会与实际创建/查询的资源不一致。
- **输出跟随分支**：合并输出用同一 `Fn::If` 表达式，一个输出名即可随环境取值，该输出不要再挂单分支 `Condition`（否则未命中时输出被整体删除）；若按分支分别输出，则每个输出挂对应分支的 `Condition`，不要输出未命中分支的 `Fn::GetAtt`。需要在某分支省略属性时可用 `ALIYUN::NoValue` 伪参数（见官方 Fn::If）。
- 只需要先后顺序、不需要取未命中分支的属性值时，用 `DependsOn` 表达依赖：官方 Resources 文档说明允许依赖 `Condition` 为假的资源，且不影响该资源的创建。

## 复用不接管既有规则生命周期

- 数据源只读，不创建、不修改、不接管既有规则；命中复用分支时，既有规则仍由原栈或栈外流程维护，本栈的创建、更新、删除都不维护它。
- **由复用切到新建是另建一条规则，不是接管既有规则**：新建分支产生新的规则与新的 ID，原被复用的规则不受影响，也不会自动纳入本栈或被自动删除。新建分支的 `ZoneName`、`Type`、`EndpointId` 创建后不可改（见创建专题“变更与删除”），切换分支不是对同一条规则的原地更新。
- **由新建切复用或移出栈管理不是条件自动保护**：创建资源条件翻转为假或移除声明可能删除现网规则；先按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)核实 `DeletionPolicy: Retain`、更改集与导入支持。合并输出仍须按查询专题核对改绑后是否重查。
- 切换前评估冲突与清理责任：既有规则仍绑定同一 VPC 且转发域名相同时，新建会违反“不同规则关联同一 VPC 时转发域名不允许相同”（见创建专题“配置判断”），须先解绑/删除既有规则或改用不同域名；旧规则的清理仍属原维护方。
- 复用分支的前提是目标规则已存在，否则查询失败（见查询专题）。

## 官方来源

- [ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[ROS Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[ROS Resources（Condition、DependsOn）](https://help.aliyun.com/zh/ros/user-guide/resources)：条件定义与关联、`Fn::If` 取值顺序与 `ALIYUN::NoValue`、`Condition` 为真才创建。
- [创建或复用已有资源用例](https://help.aliyun.com/zh/ros/use-cases/configure-parameter-associations-and-conditions-to-create-resources)：模式参数 + 条件 + `Fn::If` 的官方范式。
- [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)、[DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：必填与不可更新属性、同一组返回值。
