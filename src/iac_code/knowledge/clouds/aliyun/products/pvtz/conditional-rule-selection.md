# 按环境条件在新建与复用转发规则间二选一

## 何时采用

生产环境[复用现有规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)，测试环境[新建规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)时，用互斥条件选择 `DATASOURCE::PVTZ::Rule` 或 `ALIYUN::PVTZ::Rule`，以 `Fn::If` 合并引用。仅控制单个资源时，资源和输出使用同一 `Condition`。见[创建或复用已有资源用例](https://help.aliyun.com/zh/ros/use-cases/configure-parameter-associations-and-conditions-to-create-resources)。

## 互斥条件与分支挂载

- 用一个模式参数派生两个互斥条件，参数用 `AllowedValues` 限定为两个分支取值。条件由 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not` 定义，条件名唯一、可引用其他条件，因此也可只定义一个条件、另一个用 `Fn::Not` 取反（[官方 Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)）。常见示例（参数名、取值、条件名与逻辑 ID 均为示意）：

  ```json
  "Conditions": {
    "CreateRule": {"Fn::Equals": [{"Ref": "RuleMode"}, "create"]},
    "ReuseRule": {"Fn::Equals": [{"Ref": "RuleMode"}, "reuse"]}
  }
  ```

- 创建资源挂 `CreateRule`、数据源挂 `ReuseRule`：资源的 `Condition` 为真才创建或查询（[官方 Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）。**两个分支都必须挂条件**——创建资源留成无条件，复用环境也会再建一条规则；数据源留成无条件，新建环境会去查询未必存在的既有规则而失败。两条件不互斥或都不命中，则会同时创建与查询，或两分支都落空。
- 新建分支须写齐五个必填属性并遵守不可更新项。复用分支只写 `RuleId` 与可选的 `RefreshOptions`。`RuleId` 须指向既有规则 ID。
- 两个分支的无默认值参数均须在创建栈时传入。栈更新时是否重查由 `RefreshOptions` 控制。

## 下游引用与输出跟随分支

- 两类资源的 `Fn::GetAtt` 返回同一组八项属性（官方资源定义已核实，完整列表见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)），因此可在两分支的同名属性间合并。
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
- 从复用切到新建会产生新 ID，原规则继续由原维护方管理。新规则的 `ZoneName`、`Type`、`EndpointId` 创建后不可改。
- 切换前评估冲突与清理责任：既有规则仍绑定同一 VPC 且转发域名相同时，新建会违反“不同规则关联同一 VPC 时转发域名不允许相同”（见创建专题“配置判断”），须先解绑/删除既有规则或改用不同域名；旧规则的清理仍属原维护方。
- 复用分支的前提是目标规则已存在，否则查询失败（见查询专题）。

## 官方来源

- [ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[ROS Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[ROS Resources（Condition、DependsOn）](https://help.aliyun.com/zh/ros/user-guide/resources)：条件定义与关联、`Fn::If` 取值顺序与 `ALIYUN::NoValue`、`Condition` 为真才创建。
- [创建或复用已有资源用例](https://help.aliyun.com/zh/ros/use-cases/configure-parameter-associations-and-conditions-to-create-resources)：模式参数 + 条件 + `Fn::If` 的官方范式。
- [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)、[DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：必填与不可更新属性、同一组返回值。
