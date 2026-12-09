# 查询与条件化计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`DATASOURCE::ComputeNest::ServiceInstance` 读取已有计算巢服务实例的属性，不创建或修改实例。其必填输入为 `Properties.ServiceInstanceId`（string），可用输出及刷新策略以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。

## 查询前提与资源依赖

- **复用外部实例**：由调用方提供服务实例 ID，在数据源中以 `Ref` 引用对应的 `String` 参数。调用方必须提供已存在且符合业务目标的实例 ID；模板中的字符串本身不能证明实例存在。
- **同栈先创建后查询**：用 `Fn::GetAtt` 读取 `ALIYUN::ComputeNest::ServiceInstance` 的 `ServiceInstanceId` 输出，使数据源依赖创建资源：

  ```json
  "ServiceInstanceId": {"Fn::GetAtt": ["<创建资源逻辑ID>", "ServiceInstanceId"]}
  ```

  不要把创建资源的 `Ref` 返回值假定为实例 ID；现有资料未确认该语义。创建能力见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **栈更新刷新**：`RefreshOptions` 可选值为 `Always`、`Never`。官方摘要明确 `Never` 表示栈更新时不刷新数据源；`Always` 的完整语义和默认值未在摘要中给出，需要时查官方原文，未要求则不填。

## 条件化操作决策

按环境或开关决定查询与否时，应把模式、条件、数据源和输出作为一组检查：

- 模式参数使用 `String`，`AllowedValues` 列出全部合法模式；参数由调用方提供时，不擅自增加 `Default` 或固定值。
- 每个模式条件用 `Fn::Equals`，第一个操作数 `Ref` 模式参数，第二个为对应模式字面值。设计要求为每个模式声明条件时，即使某条件暂未引用，也应逐项保留并核对。
- 数据源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级。跳过查询时，对依赖该查询结果的输出使用一致条件，避免条件为假时仍求值。
- 条件化数据源仍按任务要求显式写出 `Properties` 和 `ServiceInstanceId`。条件为假表示不执行查询，不代表可以任意写成另一资源类型的属性结构。
- 用户指定的逻辑 ID、参数名、函数及引用目标必须原样保留；本页占位符不是固定命名。`Ref` 可引用已声明参数或资源，`Fn::GetAtt` 则必须从已声明资源读取合法输出，二者不可混用。

## 输出与易错边界

- 数据源官方输出列表包含 `UserId`、`Outputs`、`StatusDetail`、`ServiceInstanceId` 等。输出值可用 `Fn::GetAtt` 读取，但第二元素必须在数据源自己的输出列表内。
- 数据源有 `Outputs`，没有创建资源所包含的 `Output`。两者不能跨资源混用；现有资料未展开 `Outputs` 的内部结构，引用其子键前须查 schema。
- `ServiceInstanceId` 是数据源的必填输入，也是其已列出输出；这并不表示可以省略输入后靠输出反查。ID 缺失或目标不存在时，不能预期得到有效查询结果。
- 不要给数据源添加创建资源的 `Service`、`Parameters` 等输入，也不要把只读查询描述成部署或变更操作。
- 静态检查应核对显式 `Properties`、条件与引用关系、输出属性名和 JSON/YAML 可解析性。静态通过不验证实例是否存在、调用权限是否足够或云端运行时是否健康；在线校验结果也应按其真实能力范围表述。
