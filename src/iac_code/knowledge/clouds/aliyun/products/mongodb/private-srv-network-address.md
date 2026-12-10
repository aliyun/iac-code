# 申请私网 SRV 连接地址（ALIYUN::MONGODB::PrivateSrvNetworkAddress）

返回产品入口：[云数据库 MongoDB 版](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

`ALIYUN::MONGODB::PrivateSrvNetworkAddress` 为已有的云数据库 MongoDB 版实例申请私网 SRV 连接地址；不创建或修改实例本身，申请结果通过输出获取。字段约束依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-privatesrvnetworkaddress)。

## 何时采用与依赖

- 业务需要通过私网 SRV 连接串访问已有实例时采用；实例本身的创建见[创建实例与配置选型](knowledge://clouds/aliyun/products/mongodb/instance-provisioning.md)。
- 必填属性 `DBInstanceId`（string）指向目标实例，实例须已存在：
  - 同栈新建实例：用 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}` 引用 `ALIYUN::MONGODB::Instance` 的输出，自动形成隐式依赖，确保实例创建完成后再申请地址。
  - 栈外已有实例：声明 String 参数并以 `{"Ref": "<参数名>"}` 传入实例 ID。
- 官方 schema 摘录仅给出 `DBInstanceId` 属性与 `PrivateSrvConnectionStringUri` 输出；其他可选属性或条件必选项未给出，任务必需时查 `GetResourceType`，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 与全局 IP 白名单模板没有必需依赖，是否组合按业务需要与官方文档确认。

## 申请前提

申请所需的环境条件（实例网络类型、部署形态（副本集/分片集群）是否支持私网 SRV 地址、引擎版本与实例状态要求）未随官方 schema 摘录给出；生成模板前用 `GetResourceType` 与官方文档核对，无法确认时如实说明，不写入未经核实的前提，也不把单次场景选择推广为产品全局限制。

## 输出与引用

- 唯一已知输出（`Fn::GetAtt`）：`PrivateSrvConnectionStringUri`（申请到的私网 SRV 连接地址 URI）。在 `Outputs` 中输出连接地址时写 `{"Fn::GetAtt": ["<本资源逻辑ID>", "PrivateSrvConnectionStringUri"]}`。
- 它不是实例的 `ConnectionURI`，也不在查询数据源的输出列表中（对照见主入口的跨资源易错边界）；`DBInstanceId` 在本资源上是输入而非输出。
- 本资源 `Ref` 返回值未在官方 schema 摘录中列出；需要明确的私网 SRV 连接串时用 `Fn::GetAtt` 取 `PrivateSrvConnectionStringUri`，以 `Ref` 取标识前先核对官方文档或 `GetResourceType`。

最短局部片段（占位符仅示意结构，参数需在 `Parameters` 中声明）：

```json
"Properties": {
  "DBInstanceId": {"Ref": "<实例ID参数名>"}
}
```
