# 配置实例 IP 白名单

本专题面向用 `ALIYUN::Memcache::Whitelist` 控制 Memcache 实例来源 IP 的场景，说明如何选择目标实例、组织 IP 列表与分组，以及容易踩的依赖和格式边界。字段事实以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472)为准。

## 何时采用

- 需要限制哪些来源 IP 可以访问目标实例时配置白名单；白名单只作用于 `InstanceId` 指定的实例，不是产品级或账号级全局配置。
- 需要为同一实例维护多个白名单分组，或用分组属性区分用途、可见性时，再评估 `SecurityIpGroupName` 与 `SecurityIpGroupAttribute`，不要默认添加隐藏分组。
- 修改白名单会直接改变可访问来源；调整前确认仍需访问实例的来源仍包含在列表中。

## 目标实例选择

- 实例由本栈创建时，`InstanceId` 引用实例资源的 `InstanceId` 输出，ROS 依据引用先创建实例、再创建白名单。最短局部片段如下（占位符以实际模板为准）：

```json
"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
```

- 实例已存在且不由本栈创建时，`InstanceId` 引用调用方提供的实例 ID 参数，例如 `{"Ref": "<实例ID参数名>"}`；不要为了填这个字段而额外创建实例。模板本身不验证既有实例是否存在，实际创建或更新失败需结合错误信息排查。
- 实例资源才提供 `InstanceId` 输出；白名单资源本身没有该输出。需要输出或引用实例 ID 时，从实例资源或调用方提供的实例 ID 取。
- 若白名单资源绑定 `Condition`，引用该资源属性的输出也应绑定同一条件，避免条件不成立时输出未创建资源。

## IP 列表与分组

- `InstanceId` 与 `SecurityIps` 必填。`SecurityIps` 是字符串，不是数组；官方说明单个白名单最多 1,000 个 IP。多个 IP 的常见写法是用英文逗号分隔，完整分隔与地址语法以资源定义为准，不要把常见示例当作完整校验白名单。
- `SecurityIpGroupName` 可选，用于分组名称；长度为 2–32，模式为 `[a-z][a-zA-Z0-9_]*[a-zA-Z0-9]`，即小写字母开头、字母或数字结尾，中间可含字母、数字、下划线。未指定时的默认分组行为在摘录中截断，使用前查资源定义。
- 官方警告系统生成的白名单分组不可修改；目标是系统分组时，应改用用户自建分组或向用户确认，不能当作普通可编辑分组。
- `SecurityIpGroupAttribute` 可选，默认为空，用于区分分组属性；官方说明标记为隐藏的分组不会在控制台展示，完整语义以资源定义为准。
- 配置结果可用 `Fn::GetAtt` 输出 `SecurityIpGroupAttribute`、`SecurityIpGroupName`、`SecurityIps`，用于核对结果；不要引用未列出的字段。

## 易错边界

- `SecurityIps` 写成 JSON 数组会导致类型不匹配；多值格式按资源定义的字符串语法处理。
- 分组名不能以大写字母或数字开头，不能以下划线结尾；长度不足 2 或超过 32 也不满足约束。
- `SecurityIpGroupAttribute` 与 `SecurityIpGroupName` 是不同字段：前者描述分组属性与隐藏语义，后者是分组名称，不能互相替代。
- 先确定实例来源（同栈创建或已有实例 ID）再配置白名单；实例资源不反向感知白名单。
- 白名单配置完成不代表目标实例已创建、权限已放通或网络连通；这些属于部署与运行期验证。

## 官方来源

- `ALIYUN::Memcache::Whitelist` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472
- `ALIYUN::Memcache::Instance` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539
- 云数据库 Memcache 版产品指南：https://help.aliyun.com/zh/memcache/
