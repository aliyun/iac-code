# 阿里云 ROS 资源编排

批量删除或释放存量云资源时，优先评估 [ROS 资源清理](knowledge://clouds/aliyun/products/ros/resource-cleaner.md)（`ALIYUN::ROS::ResourceCleaner`）。先扫描并确认目标及关联影响，再执行清理。

用流水线按环境传参、部署和回收资源栈，见 [ROS 与 CI/CD 流水线集成](knowledge://clouds/aliyun/products/ros/ci-cd.md)。

## ROS 原生模板及通过 ROS 部署的 Terraform 模板

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [Terraform 模板最佳实践](knowledge://clouds/aliyun/products/ros/terraform-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云 ROS 产品目录](knowledge://clouds/aliyun/products/ros/product-catalog.md)
- [外部平台建栈的角色分工与模板来源限制](knowledge://clouds/aliyun/products/ros/stack-roles.md)
- [CLI 与 SDK 传参、接入点、请求重试、栈并发控制与输出查询](knowledge://clouds/aliyun/products/ros/stack-api.md)
- [资源栈回调配置与回滚结果判断](knowledge://clouds/aliyun/products/ros/stack-notifications.md)
- [资源栈组的账号移动、自动部署与保留资源栈](knowledge://clouds/aliyun/products/ros/stack-groups.md)
- [已有资源导入、标识符与配置偏差检测](knowledge://clouds/aliyun/products/ros/resource-import.md)
