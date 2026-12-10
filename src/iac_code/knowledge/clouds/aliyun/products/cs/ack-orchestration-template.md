# 管理 ACK 应用编排模板

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::ACK::Template` 的适用边界与会影响配置判断的字段；完整约束按官方资源元数据核对。

## 何时采用

需要把 Kubernetes 应用编排 YAML 保存或管理为 ACK 模板对象时使用 `ALIYUN::ACK::Template`。它管理编排模板对象，不创建集群、节点池或工作负载运行实例；集群基础设施仍使用 ACK 集群与节点池资源。用户已给出模板名称和 YAML 内容时，通过参数或用户指定值传入，不要替调用方补写业务 YAML。

## 字段判断

- `Template` 必填，传 Kubernetes YAML 内容字符串；不要把 YAML 当作对象，也不要把集群 ROS 模板内容写入该字段。
- `TemplateName` 必填，使用 Kubernetes 名称。官方摘录给出 1~63 个字符及以字母、数字、汉字、短划线为主的常见模式；因摘录不完整，完整规则以官方资源元数据为准。
- `Description`、`TemplateTag`、`TemplateType` 为可选。`TemplateType` 的常见示例为 `kubernetes`；未指定 `TemplateTag` 时官方说明会使用模板类型作为标签值。不要把 `TemplateType` 当成 ACK 集群形态字段。
- 可用返回属性为 `CreateTime` 与 `TemplateId`。需要引用模板对象时优先使用 `TemplateId`。

## 易错边界

该资源只证明模板对象声明，不代表 YAML 已通过 Kubernetes 校验、应用已部署或集群可访问。编排内容中的镜像、命名空间、权限和运行依赖需在部署前结合目标集群确认。

## 官方来源

- `ROS/GetResourceType`：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
