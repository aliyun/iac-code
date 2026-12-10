# ENS ROS Schema 查询与冲突处理

返回[边缘节点服务 ENS 产品参考](knowledge://clouds/aliyun/products/ens/ens.md)。

## 何时查询

- 产品定位、能力边界和操作入口先读[ENS 官方产品文档](https://help.aliyun.com/zh/ens/)；ROS 模板字段约束以目标资源 schema 为准。
- 本目录专题已覆盖目标场景需要的用途、依赖以及已核对的字段与输出，且没有冲突、截断影响结论或版本差异时，直接使用现有内容，不再发起确认性查询。
- 出现以下情况必须查目标官方 schema：字段未覆盖、嵌套子字段或完整属性路径不明、版本差异、不同来源冲突、截断描述会影响必填或引用语义、需要确认完整枚举或校验规则。

## 查询入口与取舍

1. 先定位资源类型和业务目标：创建实例用 `ALIYUN::ENS::Instance`，查询实例用 `DATASOURCE::ENS::Instance`，网络与 ACL 生命周期分别用 `ALIYUN::ENS::Network`、`ALIYUN::ENS::NetworkAcl`，只建立绑定时用 `ALIYUN::ENS::NetworkAclAssociation`。
2. 需要精确 schema 时，优先查对应官方 ROS 资源定义；如需机器可读定义，用 `GetResourceType` 并在 `ResourceType` 参数中传入完整类型名。工具可用时选择 `aliyun_api`（product `ros`，action `GetResourceType`）；没有该工具时用 `aliyun_api_doc`（product `ROS`，action `GetResourceType`）。
3. 使用示例、语义说明或产品操作细节可用 `aliyun_doc_search` 或 ENS/ROS 官方文档；不要用宽泛搜索结果替代目标资源 schema，也不要按 API/SDK 字段名推断 ROS 层级。
4. 离线或网络工具不可用时，使用已核对的离线官方摘录；仍未确认的字段保留官方查询入口，不推断缺失细节，也不把“查询失败”当成字段不存在或能力不支持。

## 冲突与部分取值

- 多个来源冲突时，以当前目标资源 schema 为优先依据；产品能力叙述与字段约束冲突时，分别核对产品文档和资源 schema，并把仍无法确认的边界留给查询入口。
- 摘录只给出部分取值时，只能称为常见示例并链接官方完整定义，不得写成完整枚举或校验白名单。
- 官方 URL 记录出处，不要求当前环境联网；资料不足不代表库存、权限、部署或运行时状态已验证。
