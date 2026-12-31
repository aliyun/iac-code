# ROS 资源导入与偏差检测

## 将已有资源纳入资源栈

- 导入已有 ECS 等资源创建新栈时，先确认资源类型支持导入，准备描述现状的模板。创建并检查 `IMPORT` 更改集，再执行更改集。普通建栈会按模板创建资源。
- 按资源类型核对导入标识符，可查 `GetTemplateSummary` 返回的 `ResourceIdentifierSummaries`。确认目标账号和地域，用 `ResourcesToImport` 指定模板中的逻辑资源及对应标识符。
- 待导入资源必须声明 `DeletionPolicy`，建议用 `Retain` 防止后续误删。缺少必填属性、参数值非法或目标不存在都可能导致失败。模板校验通过不保证导入成功。

## 配置是否必须一致

- 对 `ALIYUN::ECS::Instance`，用 `InstanceId` 识别已有实例。合法的规格或镜像与实际不同，不一定导致导入失败。识别目标时不会逐项比对配置，识别成功也不保证更改集执行成功。
- 导入前先查询实例现状，按实际规格、镜像和网络配置填写模板。发现差异先核实并修正，避免后续更新时误改资源。
- 导入成功不代表配置一致。导入后做偏差检测，比较模板与实际配置。仅能核对支持检测的属性，可查 `GetResourceType` 的属性级 `SupportDriftDetection`，其余项需另行核实。

参考 [资源导入](https://help.aliyun.com/zh/ros/user-guide/overview-6)、[创建导入更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-creating-a-change-set)、[偏差检测及限制](https://help.aliyun.com/zh/ros/user-guide/overview)。
