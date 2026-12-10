# 查询与条件化计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`DATASOURCE::ComputeNest::ServiceInstance` 读取已有计算巢服务实例的属性，不创建或修改实例，查询结果可供其他资源或模板输出引用。必填输入为 `Properties.ServiceInstanceId`（string）；可用输出与刷新策略以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。

## 查询前提与 ID 传递

- **复用外部实例**：调用方提供已存在且符合业务目标的实例 ID，数据源以 `Ref` 引用对应的 `String` 参数；模板中的字符串本身不能证明实例存在。
- **同栈先创建后查询**：用 `Fn::GetAtt` 读取 `ALIYUN::ComputeNest::ServiceInstance` 的 `ServiceInstanceId` 输出，使数据源依赖创建资源，ROS 按引用依赖先创建后查询：

  ```json
  "ServiceInstanceId": {"Fn::GetAtt": ["<创建资源逻辑ID>", "ServiceInstanceId"]}
  ```

  创建资源的 `Ref` 返回语义未由现有资料确认，不要假定它等同于实例 ID。占位符不是固定命名。创建能力见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **栈更新刷新**：`RefreshOptions` 可选值为 `Always`、`Never`。官方摘要明确 `Never` 表示栈更新时不刷新数据源；`Always` 的完整语义与默认值未在摘要中给出，需要时查官方原文；未要求则不填。

## 条件化查询与 Condition 层级

按环境或开关决定查询与否时，把模式、条件、数据源和输出作为一组检查：

- 模式参数使用 `String`，`AllowedValues` 列出全部合法模式；参数由调用方提供时，不擅自增加 `Default` 或固定值。
- 每个模式条件用 `Fn::Equals`，第一个操作数 `Ref` 模式参数，第二个为对应模式字面值。
- 数据源的 `Condition` 与 `Type`、`Properties` 同级；输出的 `Condition` 与 `Value` 同级，均不写在 `Properties` 内。条件为假时不执行查询，输出也不生效。最短局部示意（占位符，非完整模板）：

  ```json
  "<资源逻辑ID>": {"Type": "DATASOURCE::ComputeNest::ServiceInstance", "Condition": "<条件名>", "Properties": {"ServiceInstanceId": {"Ref": "<实例ID参数名>"}}}
  ```

  ```json
  "<输出名>": {"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "UserId"]}}
  ```

- 条件化不豁免必需结构：数据源仍须显式写出 `Properties` 与必填 `ServiceInstanceId`。资源与输出的条件一致性纪律见部署专题。

## 输出选择与 Fn::GetAtt 限制

- 输出值用 `Fn::GetAtt` 读取，第二元素必须在数据源自身的输出列表内；`UserId`、`Outputs`、`StatusDetail`、`ServiceInstanceId` 均在列表内（常见示例，完整列表见官方 schema）。两类资源的输出列表都包含 `UserId`，对数据源取 `UserId` 合法：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "UserId"]}
  ```

  通用引用目标规则见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)；列表外属性不得臆造。
- **Output/Outputs 对照**：创建资源同时列出 `Output` 与 `Outputs`；数据源只有 `Outputs`，对数据源取 `Output` 属非法属性。二者语义与内部结构现有资料未给出，不能因名称相近互换或跨资源混用，引用子键前查官方 schema。

## 易错边界

- `ServiceInstanceId` 既是必填输入也是已列出输出，但不能省略输入靠输出反查；ID 缺失或目标不存在时得不到有效查询结果。
- 不要给数据源添加创建资源的 `Service`、`Parameters` 等输入，也不要把只读查询描述成部署或变更操作。
- 模板逐项静态检查与验证边界见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
