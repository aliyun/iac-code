# SAE 保密字典：镜像鉴权材料形态选型

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，只回答「这份凭据该不该用 `ALIYUN::SAE::Secret` 承载」。判定通过后的四项必填、`Data` 包裹格式、默认命名空间写法、更新边界与输出接线见[保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)，本页不重复。命名空间新建、复用与纳管回入口 Namespace 分流；承载普通键值配置时才读[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)，Secret 任务不预读。

## 何时采用

- 应用以镜像方式部署到 SAE、需从镜像仓库拉取镜像，调用方已准备或即将准备仓库凭据，由 ROS 栈新建保密字典承载。
- 该类型是创建型资源，由栈在已有命名空间内新建保密字典，不能用只读查询代替，也不替代命名空间资源或应用部署。
- 用途与材料形态是两个独立条件，官方已核实范围是二者的合取，只对上其中一个不构成选用依据。[ALIYUN::SAE::Secret 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret) 的「当前支持的 Secret 实例类型」只列出 `kubernetes.io/dockerconfigjson`，说明为「存储镜像仓库用户名和密码的保密字典，用于部署时拉取镜像鉴权」：用途与材料形态写在同一句里，缺一即超出已核实范围。

## 双匹配判定

| 用途 | 材料形态 | 匹配结论 | 动作 |
|---|---|---|---|
| 部署时拉取镜像鉴权 | 镜像仓库用户名和密码（成对账号口令） | 双匹配，落在资源页已列类型内 | 选用 `ALIYUN::SAE::Secret`，属性 `SecretType` 逐字填 `kubernetes.io/dockerconfigjson`（属性取值，不等于给参数加单值 `AllowedValues`），转必填与接线专题 |
| 部署时拉取镜像鉴权 | 证书与私钥、访问令牌、SSH 私钥、AccessKey 对、签名验签密钥等非账号口令材料 | 用途匹配、材料形态未获官方确认 | 停止套用：不硬填类型、不生成模板、不宣称可部署，按下方路径核实后再决定 |
| 部署拉取镜像以外的用途（如流水线推送镜像、单纯托管一份账号口令） | 恰为镜像仓库用户名和密码 | 材料形态匹配、用途未获官方确认 | 停止套用：材料对上也不构成选用依据，按下方路径核实该用途是否在支持范围内 |
| 数据库口令、接口密钥等非镜像凭据 | 任意 | 用途不匹配 | 停止选用；不硬填 `kubernetes.io/dockerconfigjson`，也不改用 `ALIYUN::SAE::ConfigMap` 存凭据绕过用途核对 |
| 用途或材料形态任一项说不清 | 未知 | 判定不成立 | 先向调用方确认这两项再回本表，不默认按镜像仓库用户名密码处理，不按「都是敏感数据」推断可用 |

- **选型只决定类型与属性取值**：`SecretType` 的固定值是属性值，不是参数取值限制，不据此派生 `AllowedValues` 或 `Default`，也不把资源「当前支持」范围当作调用方指定的限制；参数声明字段按调用方逐项点名的清单写，完整规则见[保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- 材料形态按调用方实际准备的凭据内容判断，不按参数名、变量名、文件名或「同属镜像相关」推断；用途相同也不代表材料形态已获支持。
- **材料是配置文件或编码串时**：先确认其内容本质是否就是仓库用户名和密码；能确认等价于账号口令才按双匹配继续，不能确认按「材料形态未确认」停止核实，不因文件名、后缀或类型名看起来匹配就放行。
- **停止不等于否定**：停止只表示超出已核实范围，既不断言其他材料必然失败，也不把保密字典当通用配置／证书存储；不推断可存任意敏感数据或已加密，`NoEcho` 只遮蔽回显、不是加密。

## schema 允许取值不等于支持用途

`GetResourceType` 属性摘要中 `SecretType` 的 `AllowedValues` 另列出 `Opaque`、`kubernetes.io/tls`，比资源页「当前支持」更宽（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。

- schema 允许取值是语法层可接受的取值，不是支持用途白名单，不代表该用途已获官方支持或 SAE 镜像拉取链路可用；同样不据此断言这些取值必然失败，不按 Kubernetes 原生 Secret 类型语义推断。
- 用途与材料形态都已落在资源页已列范围（`kubernetes.io/dockerconfigjson` ＋用户名和密码）时双匹配成立，该差异不改变结论，不必为此另读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。
- 确需其他类型或其他材料形态，先按下方路径核实再决定。

## 停止后的核实路径

1. 读[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)的完整「当前支持」说明，确认是否已列出该材料形态对应的类型与用途；字段未覆盖、摘录截断或两处出处冲突按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续。
2. 仍需当前 schema 时用 ROS `GetResourceType` 查询 `ALIYUN::SAE::Secret`（[API 说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)），确认 `SecretType` 当前取值范围。
3. 类型语义与 SAE 侧用法按 [SAE 官方文档](https://help.aliyun.com/zh/sae/)的镜像部署说明核实，确认该材料形态在部署拉取镜像时如何被使用；不按 Kubernetes 原生 Secret 类型语义推断，也不套用其他产品凭据资源（如 KMS Secret）的定义。`dockerconfigjson` 内层键名不在资源页摘录内，不臆造键名或应用侧属性。
4. 仍不足就把结论限定为「未确认」，保留上述官方入口，不生成模板、不宣称可部署。页面抓取失败或网络错误只说明本次未取到证据，不代表类型不受支持；同一查询不反复重试，改用本页链接与[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核对。

## 给出结论时的逐项复核

选型结论逐项写明，缺任一项即视为未判定：用途（是否为部署拉取镜像鉴权）→ 材料形态（是否为镜像仓库用户名和密码）→ 匹配结论（双匹配／仅用途匹配／用途不匹配（含仅材料匹配）／未知）→ 动作（选用并给出类型，或停止并给出核实入口）→ 官方依据（资源页 `SecretType` 说明链接，必要时附 `GetResourceType`）。停止时同样给全五项与停止理由，不用「可能支持」「一般可以」「schema 允许」或「都是敏感数据」替代结论。

## 依赖与易错边界

- 命名空间依赖：`NamespaceId` 必填且目标命名空间须先存在，默认与自定义命名空间写法不同，同栈新建时由命名空间资源输出建立先创建后使用的依赖；按[保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)核对，本页判定不替代命名空间核对。
- 材料形态或类型变化不是原地轮换：`SecretType` 不允许更新，按新建或替换规划，变更分流见[保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)的变更表。
- 只核用途、漏核材料形态，是把其他鉴权材料误当已支持的最常见原因，两项都要出现在结论里。
- 判定只决定该类型能否承载这份凭据，不代表应用已用上凭据；应用侧引用与重新拉取镜像的生效联动见[保密字典配置与变更边界](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- 不用 `NoEcho`、参数级校验或改用 [`ALIYUN::SAE::ConfigMap`](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md) 绕过判定：它们不扩大资源当前支持用途，也不说明可存任意敏感数据或已加密；配置项侧的加密与敏感数据适用性同样不在其官方定义内。
- 真实凭据由调用方参数传入，模板、示例与输出不写凭据。
