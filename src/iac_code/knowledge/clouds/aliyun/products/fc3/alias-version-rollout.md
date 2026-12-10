# 旧版服务别名最小切换

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页适用于旧版 `ALIYUN::FC` 服务体系中的既有别名切换；FC3 没有 Service 层级，函数版本见[FC3 函数与版本](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。

## 版本与别名分别负责什么

`ALIYUN::FC::Version` 为旧版 Service 发布版本，`Fn::GetAtt` 的 `VersionId` 输出可供后续按版本引用；发布依赖与字段见[旧版服务版本发布](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md)及 [Version Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)。它不是 `ALIYUN::FC3::FunctionVersion`，后者按 `FunctionName` 定位，不能套用旧版 `VersionId` 输出。

`ALIYUN::FC::Alias` 在 Service 上建立稳定别名，`AliasName`、`ServiceName` 必填，`ServiceName` 长度 1~128。`VersionId` 是可选的主版本指向，官方属性表标记为允许更新；`Description`、`AdditionalVersion`、`AdditionalWeight` 可选，附加版本权重范围为 0~100，且附加版本不得与主版本相同。可输出 `AliasName`、`ServiceName`、`VersionId`，完整定义与示例见 [Alias Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-alias#concept-2454767)。

别名只能指向已发布版本，不能指向 `LATEST`；发布新版本不会自动移动已有别名。只有一个目标版本时不需要 `AdditionalVersion` 与 `AdditionalWeight`；需要把部分流量导向附加版本时才配置这两项。产品语义见[管理别名](https://help.aliyun.com/zh/functioncompute/manage-aliases)、[使用版本](https://help.aliyun.com/zh/functioncompute/use-versions)和[版本与别名灰度发布](https://help.aliyun.com/zh/functioncompute/use-versions-and-aliases-to-implement-canary-release)。

## 仅切换既有别名的前置条件

该操作要求目标账号和地域中的 Service、目标 Function、旧已发布版本、新已发布版本均已存在，两个版本属于同一 Service，该 Service 包含目标函数，并且调用方具备相应权限。目标 Alias 还必须已经存在且由当前栈管理；账号中已有但未纳入该栈管理的同名 Alias，不能靠在模板中新增同名资源来断言完成切换，资源导入或纳管须另行核实。

按以下顺序核对，避免把“账号中存在”误当成“当前栈可以更新”：

1. 先读当前栈模板和本次实际参数输入，按逻辑 ID 找到目标 Alias，记录 `AliasName`、`ServiceName`、`VersionId` 及描述、灰度等既有值，再结合栈资源状态确认它确由当前栈管理。
2. 在目标账号和地域核对 Service、目标 Function 以及新旧已发布版本。Alias、Version 的字段分别按上述 ROS Schema 核对，发布和灰度语义按产品指南核对；不要用 `ALIYUN::FC3::FunctionVersion` 或 API 请求体猜补旧版 Alias、Version 字段。

先完成新版本发布，再执行别名单独切换。若同一次模板变更新增 `ALIYUN::FC::Version`、修改 Function 或首次创建 Alias，变更范围就不可能只有 Alias 的版本指向。若还要调整灰度配置，也应单独设计：尤其既有 `AdditionalVersion` 已等于目标 `VersionId` 时，会与附加版本不得同于主版本的约束冲突，不能直接套用纯切换。

## 模板只改版本指向

保留目标 Alias 的逻辑 ID、`AliasName`、`ServiceName`、资源级设置，以及原有的 `Description`、`AdditionalVersion`、`AdditionalWeight` 和其他既有属性，也保持其他资源、参数定义、条件和输出不变。只把现有 `Properties.VersionId` 从旧版本值或旧引用改为新版本值或新引用，目标必须是已发布版本。例如新版本号由已声明参数提供时，变更后的唯一属性行可写为：

```json
"VersionId": {"Ref": "NewVersionId"}
```

`NewVersionId` 只是占位符，不是固定参数名或版本值。原模板使用字面量时只替换版本值；原模板始终引用同一个目标版本参数时，模板文本可以不变，仅改变调用方传入的该参数。不要为切换而改别名名称、服务名或逻辑 ID，也不要借机增删可选属性。

## 如何验证变更范围

1. 对变更前后的规范化 JSON 做结构化比较：直接编辑模板时，唯一差异路径为同一 Alias 的 `Properties.VersionId`；Parameters、其他 Resources、Conditions、Outputs 及 Alias 的其余属性保持不变。固定参数引用方式下，模板无差异，输入差异也只能是该版本参数。
2. 预览 ROS 变更集：目标仅是既有 Alias 的主版本指向更新，不替换 Alias，也不出现其他资源的新增、修改、删除或替换；Alias 的名称、服务、描述和灰度配置均保持原值。若预览超出范围，应停止并回查表达式、参数输入和模板漂移，不能把预期当成结果。
3. 部署后的别名解析和实际执行版本属于云端结果，须另行验证；可结合调用时的 `qualifier` 与实际解析的 `versionId` 核对。离线差异、模板校验和变更集检查均不等于部署成功或运行时验证通过。

## 与触发器和只读查询衔接

旧版 `ALIYUN::FC::Trigger` 以 `ServiceName`、`FunctionName` 定位函数，`Qualifier` 可选、默认 `LATEST`。FC API 将 qualifier 解释为服务的版本或别名：触发器已指向该 Alias 时，切换主版本不需要修改触发器的 `Qualifier`，因此它也不应出现在本次差异中；触发器若固定指向旧版本或使用 `LATEST`，不能据此认定会跟随该 Alias，另行修改 `Qualifier` 也超出单字段切换范围。[旧版 Trigger Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger) · [CreateTrigger 的 qualifier 语义](https://help.aliyun.com/zh/functioncompute/api-fc-open-2021-04-06-createtrigger)

`ALIYUN::FC3::Trigger` 的 `Qualifier` 也可选择 FC3 函数版本或别名，默认 `LATEST`，但其命名空间和依赖不同，详见[FC3 事件入口](knowledge://clouds/aliyun/products/fc3/fc3-trigger.md)；这不表示旧版 Service Alias 能跨体系绑定 FC3 函数。只需盘点旧版服务下别名而不做管理变更时，使用[DATASOURCE::FC::Aliases 只读查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)；查询可能返回空列表，且不能发布版本或代替 Alias 更新。查询到名称不证明 Alias 已由当前栈管理，也不证明新版本已经发布；空结果不能靠新增同名管理资源来“修复”。最小切换前的盘点应独立完成；不要为了核对而在切换模板中新增该数据源，否则会把额外资源纳入本次栈变更，模板差异也不再仅限版本指向。
