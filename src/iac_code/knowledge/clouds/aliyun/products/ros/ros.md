# 阿里云 ROS 资源编排

批量删除或释放存量云资源时，优先评估 [ROS 资源清理](knowledge://clouds/aliyun/products/ros/resource-cleaner.md)（`ALIYUN::ROS::ResourceCleaner`）。先扫描并确认目标及关联影响，再执行清理。

用流水线按环境传参、部署和回收资源栈，见 [ROS 与 CI/CD 流水线集成](knowledge://clouds/aliyun/products/ros/ci-cd.md)。

## ROS 原生模板及通过 ROS 部署的 Terraform 模板

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [Terraform 模板最佳实践](knowledge://clouds/aliyun/products/ros/terraform-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云 ROS 产品目录](knowledge://clouds/aliyun/products/ros/product-catalog.md)
