# 配置 IP 白名单：实例级名单与全局模板

返回[产品入口](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

## 何时用哪种机制

- 只维护单个实例的访问来源：直接写 `ALIYUN::MONGODB::Instance` 的 `SecurityIPArray`（string）。更新该属性会整体覆盖当前白名单，不是增量追加，修改前先确认完整名单（[创建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)）。
- 多实例复用、统一维护同一组 IP：用 `ALIYUN::MONGODB::GlobalSecurityIPGroup` 创建全局 IP 白名单模板，再把模板关联到实例；此后只需维护这一套模板，调整即对全部关联实例动态生效（[官方操作文档](https://help.aliyun.com/zh/mongodb/user-guide/configure-an-ip-whitelist-template)）。
- 查询实例当前白名单：`DATASOURCE::MONGODB::Instance` 输出 `SecurityIps` / `SecurityIpList`（[查询实例信息](knowledge://clouds/aliyun/products/mongodb/query-instance.md)）。
- 三者分属不同资源、类型与层级（实例级 string、模板内 list、数据源只读输出），不可互换，也不可跨资源 `Fn::GetAtt`。

## 全局白名单模板（ALIYUN::MONGODB::GlobalSecurityIPGroup）

创建可复用的白名单模板，不创建或修改实例，与实例资源无必需依赖，可独立声明。资源定义见 [ALIYUN::MONGODB::GlobalSecurityIPGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-globalsecurityipgroup)。

- 必填属性只有两个：`GlobalIgName`（string，模板名称；命名规则细节未随官方摘录给出，需要时核对官方 schema 或文档）与 `GlobalSecurityIpList`（list，IP 地址或网段列表，1–1000 项，条目不可重复；数量上限见资源文档，条目规则见[官方操作文档](https://help.aliyun.com/zh/mongodb/user-guide/configure-an-ip-whitelist-template)）。
- 最短局部片段（占位符仅示意结构，逻辑 ID 与参数名以用户指定为准并逐字保留）：

```json
"<白名单逻辑ID>": {
  "Type": "ALIYUN::MONGODB::GlobalSecurityIPGroup",
  "Properties": {
    "GlobalIgName": {"Ref": "<名称参数名>"},
    "GlobalSecurityIpList": {"Ref": "<名单参数名>"}
  }
}
```

- 调用方以 JSON 数组整体提供名单时，可用 `Json` 类型参数承接并以 `Ref` 传入（官方示例即此写法）；参数类型（Json）与属性类型（list）分属不同层级，不得以参数类型推断属性结构。
- `Fn::GetAtt` 可用输出：`GlobalIgName`、`GlobalSecurityGroupId`、`GlobalSecurityIpList`。`GlobalSecurityGroupId` 是模板 ID，常用于 `Outputs` 或传给需要模板 ID 的资源；不要与实例的 ECS 安全组属性 `SecurityGroupId` 混淆。官方摘录未明示 `Ref` 返回值，取模板标识用 `Fn::GetAtt` 取 `GlobalSecurityGroupId`，用 `Ref` 前先核对官方文档或 GetResourceType。

## 关联实例的边界

创建模板不等于对实例生效：该资源不含实例关联属性，关联实例是独立操作。依据[官方操作文档](https://help.aliyun.com/zh/mongodb/user-guide/configure-an-ip-whitelist-template)：

- 白名单模板功能仅支持云盘版副本集和云盘版分片集群实例。
- 实例仅能关联同地域的模板；单个实例可关联多个模板。
- 关联后 MongoDB 在目标实例中增加该白名单分组，不影响实例原有白名单设置；取消关联会移除该分组，对应 IP 将无法连接实例，操作需谨慎。
- 控制台在“IP 白名单模板”页创建/修改模板并选择关联实例。`ALIYUN::MONGODB::Instance` 的官方属性摘要未给出把模板绑定到实例的 ROS 属性；需要在模板内完成关联时，先核对官方文档或 `ROS/GetResourceType`，不得凭 API/SDK 参数推断。

## 敏感配置遮罩

白名单属敏感配置时：承接名单的参数设 `NoEcho: true`，在创建或查看资源栈时遮罩参数值；若确需输出名单（输出 `GlobalSecurityIpList`），在对应输出项也设 `NoEcho: true`——参数与输出各自配置遮罩。一般只输出 `GlobalSecurityGroupId` 即可。输出遮罩语法见 [ROS Outputs 文档](https://help.aliyun.com/zh/ros/user-guide/outputs)。
