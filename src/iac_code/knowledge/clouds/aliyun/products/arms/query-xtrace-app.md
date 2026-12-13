# 复用已有 XTrace 应用：查询与引用

`DATASOURCE::ARMS::XTraceApp` 是只读数据源，按 `Pid` 查询一个**已存在**的 XTrace（应用监控）应用，把应用名称、创建时间、资源组与标签带进模板供输出或其他资源引用；它不创建、不修改、不纳管该应用。资源定义与完整属性表：https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp

## 复用已有与同栈创建的选择

- 应用已在控制台或其他栈中创建，本栈只需要其名称、资源组、标签、创建时间等信息：用本数据源，`Pid` 由调用方提供（字面值或 `Ref` 已声明参数），不在模板里硬编码环境相关值。
- 需要随本栈创建并管理应用：数据源不适用。本目录未覆盖创建 XTrace 应用的 ROS 资源类型，如有需要查官方 ROS 资源目录确认；不要用 `ALIYUN::ARMS::Rum` 代替，它创建的是 RUM 应用（见[创建 RUM 真实用户监控应用](knowledge://clouds/aliyun/products/arms/create-rum-app.md)）。
- 不要把 RUM 应用返回的 `Pid` 默认当作这里的查询条件，跨资源边界见主入口「核心选型」。

最小局部片段：

```json
"Properties": { "Pid": { "Ref": "<XTracePidParam>" } }
```

## 查询前提与刷新决策

- `Pid`（必填）：待查询应用的进程标识，必须指向查询前已存在的应用；数据源不会创建目标应用，目标不存在时查询失败。
- `RefreshOptions`（可选）：栈更新时数据源资源的刷新策略，枚举 `Always`、`Never`。`Never` 表示栈更新时不刷新数据源，沿用已有查询结果；`Always` 的完整语义与默认值官方摘要未给出，需要精确行为时按[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)核对官方文档或 `GetResourceType`，不要凭字面推断。
- 只有在确实需要控制「栈更新时是否重新读取应用信息」时才设置该属性：应用名称、标签、资源组可能在栈外被修改，是否在更新时同步取决于业务对信息时效性的要求，不要为「字段齐全」而补写默认值。

## 条件查询

仅在部分环境需要查询时，用模式参数加 `Conditions` 控制：数据源与引用其属性的输出挂**同一**条件，避免条件不成立时输出引用未创建的资源；条件声明规则与逐允许值声明要求见[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)。最小局部片段（占位符按实际命名替换）：

```json
"Conditions": { "<UseEnv>": { "Fn::Equals": [{ "Ref": "<EnvParam>" }, "<env-value>"] } }
```

```json
"<Query>": {
  "Type": "DATASOURCE::ARMS::XTraceApp",
  "Condition": "<UseEnv>",
  "Properties": { "Pid": { "Ref": "<PidParam>" } }
}
```

输出侧使用 `{"Fn::GetAtt": ["<Query>", "Pid"]}`，并为该输出声明相同的 `"Condition": "<UseEnv>"`。

## 读取结果与易错的方向差异

- 合法 `Fn::GetAtt` 返回属性：`CreateTime`、`Pid`、`ResourceGroupId`、`Tags`、`XTraceAppName`，形如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "XTraceAppName"]}`；逻辑 ID 以用户指定为准，属性名必须在上述返回列表内。返回 `Tags` 的结构官方摘要未展开，需要嵌套解析时查官方 schema。
- 可写属性只有 `Pid` 与 `RefreshOptions`；`CreateTime`、`XTraceAppName`、`Tags`、`ResourceGroupId` 只能读取，写入 `Properties` 会出错。
- `Pid` 同名双角色：`Properties.Pid` 是查询条件（输入），`Fn::GetAtt` 取到的 `Pid` 是查询结果（输出），层级不同；Outputs 中应通过 `Fn::GetAtt` 获取返回属性。
- `Tags`、`ResourceGroupId` 在 `ALIYUN::ARMS::Rum` 中是可写输入，在本数据源中是只读输出，方向相反，勿混用。
- `RefreshOptions` 写成枚举外的值，或在未确认语义时臆断默认行为。
