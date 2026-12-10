# 管理 Kubernetes 编排模板

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页讨论 `ALIYUN::ACK::Template` 的用途、字段约束与边界；字段事实依据[ROS GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)。

## 何时采用

- 需要把 Kubernetes YAML 编排内容保存为 Container Service 模板资产时，声明 `ALIYUN::ACK::Template`。它管理模板对象本身，不是集群创建资源，也不代表 YAML 已在目标集群部署。
- 需要复用既有模板时，先按用户给定的模板 ID 或可用查询能力定位；不要通过新建 `ALIYUN::ACK::Template` 来引用既有模板。

## 关键约束

- `Template` 必填，类型为 String，内容必须是 Kubernetes YAML 字符串；不要把 YAML 对象或 JSON 对象直接写成该属性值。
- `TemplateName` 必填，官方约束长度 1~63 个字符，常见命名以数字、字母或汉字开头，后续可含数字、字母、汉字和短划线（-）；完整字符规则以目标资源定义为准。
- `Description`、`TemplateTag`、`TemplateType` 是可选字段，仅在用户要求或需要改变模板分类、展示时写入；`TemplateType` 取值 `kubernetes` 时模板显示在编排模板页面，`TemplateTag` 留空时服务可按模板类型作为标签值。
- 常见返回属性为 `CreateTime` 与 `TemplateId`；`TemplateId` 适合作为后续引用或输出。其他返回属性须先核对官方定义，不要按 CS 集群资源返回列表推断。

## 易错边界

- `ALIYUN::ACK::Template` 与集群、节点池和数据源属不同 schema；不要把集群资源属性、节点池字段或数据源返回结构套用到本资源。
- 模板内容中的镜像、RBAC、凭据与应用配置需按 Kubernetes 与 ACK 约束另行确认；敏感值不得写入模板明文。
- 模板创建成功不代表集群可用、应用发布成功或镜像可拉取。实际部署结果在资源栈执行后结合真实环境确认。

官方依据：[ROS GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
