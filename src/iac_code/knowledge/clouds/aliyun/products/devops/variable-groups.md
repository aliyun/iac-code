# 管理变量组与敏感值

返回[云效 DevOps 资源编排](knowledge://clouds/aliyun/products/devops/devops.md)。本专题说明 `ALIYUN::DEVOPS::VariableGroup` 的变量项、引用边界和敏感值处理；资源输入及更新约束见主入口和 [VariableGroup 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup)。

## 何时采用变量组

多个流水线配置需要共享一组命名变量，或希望独立维护变量列表时，可创建变量组并在云效流水线配置中引用。已有变量组继续复用时使用其现有 ID；需要随栈创建并导出 ID 时，使用 `ALIYUN::DEVOPS::VariableGroup` 的 `VariableGroupId` 输出。

变量组与流水线使用同一目标企业并不足以建立关联。`Pipeline` 没有直接接收 `VariableGroupId` 的 ROS 属性，必须在经核实的流水线 YAML 或云效侧配置中引用；字符串组合、外部定义与 `DependsOn` 的选择见[配置云效流水线](knowledge://clouds/aliyun/products/devops/pipeline-configuration.md)。

## 变量项依赖什么

`Variables` 是变量项列表。每一项都必须同时提供：

- `name`：string，变量名。
- `value`：string，变量值。即使业务含义是数字或布尔值，也不能据此把 ROS 属性改成数字或布尔类型。
- `isEncrypted`：boolean，表示该变量项是否加密；不能使用字符串代替布尔值。

这些字段属于 `Variables` 的列表项，不应提升为 `VariableGroup` 的顶层属性，也不能用 `Description` 替代。变量项结构以官方资源 schema 为完整定义来源，局部取值示例不构成名称或取值白名单。

## 敏感值与易错边界

`isEncrypted` 是云效变量项字段；ROS 参数的 `NoEcho` 是模板参数的显示保护，两者作用层面不同，不能互相替代。`NoEcho` 适用于 ROS `String` 参数，不要机械地加到承载变量列表的 `Json` 参数上，也不要写进资源 `Properties` 或变量项。参数定义见 [ROS Parameters 文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

显示保护不等于变量已在云效加密，设置 `isEncrypted` 也不等于模板、日志或传输过程自动获得同等保护。真实凭据不应写入知识文档或示例；实际注入方式、权限和加密效果需按云效与 ROS 的官方能力分别确认。

更新变量列表前应核对引用它的流水线配置，避免把资源更新成功误当成所有流水线运行时已采用新值。
