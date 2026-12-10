# 查询已有链路追踪（XTrace）应用

返回 [ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)。本页对应 `DATASOURCE::ARMS::XTraceApp`，字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)。

## 何时采用：复用已有与同栈创建

- 目标 XTrace 应用已由其他栈或人工创建，本栈只需读取其信息（名称、创建时间、资源组、标签）时，用本数据源按 `Pid` 查询；它只查询、不创建、不管理应用，应用生命周期不受本栈管理。
- 应用应由本栈创建和管理时，改用相应创建型资源（如[创建真实用户监控（RUM）应用](knowledge://clouds/aliyun/products/arms/arms-create-rum-app.md)、[创建浏览器监控（Retcode）应用](knowledge://clouds/aliyun/products/arms/arms-create-retcode-app.md)），数据源不能替代创建。
- 必填输入 `Pid` 由调用方提供（字面值或 `Ref` 已声明参数），必须指向查询前已存在的应用。查询不到目标时，先核对应用是否存在、`Pid` 是否正确，而不是改用创建型资源。

## 刷新策略

- 可写属性只有 `Pid` 与 `RefreshOptions`。`RefreshOptions` 可选，允许值 `Always`、`Never`：`Never` 表示栈更新时不刷新数据源；`Always` 的完整语义与默认值在离线摘要中被截断，需要精确语义时核对[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)。仅在需要控制栈更新时的刷新行为才设置，不主动补齐。

## 条件查询写法

- 按需查询时，在 `Conditions` 中用 `Fn::Equals` 比较模式参数与其允许值，并在数据源资源上挂 `Condition`；引用其返回属性的输出必须挂相同条件，否则条件不成立时输出会引用未创建的资源。
- 未被任何资源引用的条件可以合法存在；需要为每个分支逐项声明条件时逐项写入，不因未被引用而省略。

最小局部片段（通用占位命名，不是默认命名，也不是完整模板）：

```json
"Conditions": {
  "UseQuery": { "Fn::Equals": [{ "Ref": "<ModeParam>" }, "query"] }
}
```

```json
"<QueryResource>": {
  "Type": "DATASOURCE::ARMS::XTraceApp",
  "Condition": "UseQuery",
  "Properties": { "Pid": { "Ref": "<PidParam>" } }
}
```

引用该资源的输出同样挂 `"Condition": "UseQuery"`，取值用 `{"Fn::GetAtt": ["<QueryResource>", "Pid"]}` 这类表达式。

## 返回值与易错边界

- `Fn::GetAtt` 合法目标：`CreateTime`、`Pid`、`ResourceGroupId`、`Tags`、`XTraceAppName`；返回 `Tags` 的结构未在摘要中展开，需要嵌套解析时经 ROS `GetResourceType` 查官方 schema。
- `CreateTime`、`XTraceAppName`、`Tags`、`ResourceGroupId` 是只读返回属性，不能写入 `Properties`；在 Outputs 中通过 `Fn::GetAtt` 获取返回属性。
- `Pid` 同名不同层级：`Properties.Pid` 是查询条件，`Fn::GetAtt` 取到的 `Pid` 是查询结果。
- `Tags`、`ResourceGroupId` 在 [Rum 创建资源](knowledge://clouds/aliyun/products/arms/arms-create-rum-app.md)中是可写输入，在本数据源中是只读输出，方向相反，勿混用。
- 不得默认其他 ARMS 资源（如 Rum、RetcodeApp）返回的 `Pid` 可直接作为本数据源的查询输入；互通限制见产品入口。
