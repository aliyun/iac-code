# 管理 API 密钥与凭据

`ALIYUN::Bailian::ApiKey` 签发调用百炼服务的鉴权凭据，适用于以编程方式调用模型或知识库服务、且希望凭据随资源栈生命周期管理的场景。字段依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-apikey)。

## 何时用 ROS 签发

- 需要随本次部署签发新的调用凭据、并由栈统一管理其生命周期时，声明 `ALIYUN::Bailian::ApiKey`。
- 复用已有密钥时不声明该资源；已有凭据经安全渠道传入，不把明文密钥写进模板正文。

## 配置判断

- 官方摘要未列出必填属性，已核实的直属属性只有 `Description`（string，可选，密钥描述）与 `AuthSetModel`（map，可选，鉴权模型配置），均位于 `Properties` 下；无描述或鉴权配置需求时 `Properties` 可为空对象 `{}`。
- 描述等取值由调用方提供时用 `{"Ref": "<参数名>"}` 引用已声明参数，不在模板内硬编码。
- `AuthSetModel` 的内部键未在官方摘要中展开，使用前查 `GetResourceType` 或官方页面确认，不得按 API/SDK 参数名推断 ROS 嵌套。
- 工作空间归属等未覆盖字段不得凭记忆断言属性名或必填性（例如虚构 `WorkspaceId`）；无法确认时如实说明，并给出应查询的官方目标。

## 输出与凭据处理

- 已核实输出属性为 `ApiKeyId`、`Key`。取标识的局部写法：`{"Fn::GetAtt": ["<ApiKey逻辑ID>", "ApiKeyId"]}`；不使用凭记忆猜测的别名。
- `Key` 为凭据明文：优先只输出 `ApiKeyId`，仅在下游确需时输出 `Key` 并以更安全的方式传递，避免在 `Outputs` 中不必要的明文暴露；确需承载敏感值的参数设置 `NoEcho: true`。

## 易错边界

- 与 `ALIYUN::Bailian::Index` 无属性级依赖，不必为“先建密钥再建知识库”虚构引用关系；知识库配置见[创建知识库](knowledge://clouds/aliyun/products/bailian/create-knowledge-base.md)。
- 不把未核实字段写成必填，也不扩展输出清单；本页结论以官方资源定义与 `GetResourceType` 为准。
