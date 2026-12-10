# 管理全局 IP 白名单模板（ALIYUN::MONGODB::GlobalSecurityIPGroup）

返回产品入口：[云数据库 MongoDB 版](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

`ALIYUN::MONGODB::GlobalSecurityIPGroup` 创建全局 IP 白名单模板：以模板名称与 IP 名单定义一组可统一管理的白名单配置。它不创建或修改实例，必填属性不含实例引用，可独立声明，也可按需与实例资源组合。字段约束依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-globalsecurityipgroup)。

## 何时采用与依赖

- 需要集中维护一份白名单 IP 模板时采用；只调整单个实例自身的白名单时用实例属性 `SecurityIPArray`（覆盖式更新，见[创建实例与配置选型](knowledge://clouds/aliyun/products/mongodb/instance-provisioning.md)）。两者分属不同层级与机制，字段对照见主入口的跨资源易错边界。
- 把模板绑定到实例的 ROS 属性未随官方 schema 摘录给出；绑定方式使用前核对官方文档或 `GetResourceType`，不得凭 API/SDK 参数推断。

## 必填属性与名单写法

- `GlobalIgName`（string，必填）：白名单模板名称；命名规则细节见官方文档。
- `GlobalSecurityIpList`（list，必填）：白名单 IP 地址列表，schema `Length` 约束 Min 1 / Max 1000（1–1000 项）；单个 IP/网段的格式与列表项写法未随官方 schema 摘录展开，填写前查官方 schema。
- 两个属性均直接位于 `Properties` 下；官方 schema 摘录未给出其他可选属性或条件必选项，任务必需时查 `GetResourceType`。
- 调用方以 JSON 数组整体提供名单时，可用 `Json` 类型参数承接并以 `Ref` 传入 list 属性；参数类型（Json）与属性类型（list）分属不同层级，不得以参数类型推断属性结构。名单属敏感配置时参数设 `NoEcho: true`，按 ROS 参数语义在查询返回中遮罩参数值；`NoEcho` 是参数级遮罩，栈输出的遮罩规则未随官方 schema 摘录给出，需要时查 ROS 官方输出文档。

## 输出与条件开关

可用输出（`Fn::GetAtt`）：`GlobalIgName`、`GlobalSecurityGroupId`、`GlobalSecurityIpList`。

- `GlobalSecurityGroupId` 是白名单模板 ID，用于 `Outputs` 或传给需要模板 ID 的其他资源；不要与实例的 ECS 安全组属性 `SecurityGroupId` 混淆。
- 名称与名单也可回显，但名单属敏感配置时优先只输出 `GlobalSecurityGroupId`。
- 本资源 `Ref` 返回值未在官方 schema 摘录中列出；需要模板标识时用 `Fn::GetAtt` 取 `GlobalSecurityGroupId`。
- 资源可独立声明，也可按需挂 `Condition` 开关；挂条件时引用其输出的 `Outputs` 项须带相同或逻辑相容的条件，避免取未创建资源的属性。条件语法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

最短局部片段（占位符仅示意结构，参数需在 `Parameters` 中声明；名单参数为 Json 类型）：

```json
"Properties": {
  "GlobalIgName": {"Ref": "<名称参数名>"},
  "GlobalSecurityIpList": {"Ref": "<名单参数名>"}
}
```
