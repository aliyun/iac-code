# 云剪辑工程产品选型与适用场景

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。**何时不必读本页**：工程已明确由本栈新建或配置→[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)；只读已有工程→[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)；本次只做存储接入或转码分发→按主入口的存储专题。本页只回答「已确定使用点播后，本次业务是否需要由栈创建云剪辑工程」；是否该用点播存储见[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。

## 官方定位：在线剪辑面向哪类业务

- [官方产品概述](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)把在线剪辑列在广电传媒场景：面向广播电视、新闻机构等有高清转码、在线剪辑和安全管理需求的场景，点播提供存储、转发和在线剪辑能力，并结合语音、文字、视觉等多维度识别与智能审核保障内容合规。
- 同页的短视频、音视频网站、在线教育场景只强调上传、审核、转码、分发与播放，未把在线剪辑列为必要环节：在线剪辑是可选的内容生产能力，不是所有点播内容库的必经步骤。
- 同页「产品优势」的全流程媒体服务把上传、媒资管理、媒体处理、内容生产与分发播放并列：在线剪辑属于内容生产环节，与上传、转码、分发是不同环节；是否引入按本次业务是否需要内容生产判断，不随产品能力清单一起默认启用。
- [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)说明 `ALIYUN::VOD::EditingProject` 用于创建云剪辑工程，配置属性只有标题、名称与时间线；它不承担存储接入、转码或分发配置。

## 从业务场景到工程选型

1. 尚未确定是否该用点播：先按[存储选型专题](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)区分 OSS、视频直播与点播内容库，本页不重复产品边界。
2. 已确定使用点播内容库（如广播电视、新闻机构的媒资库）：确认本次需求是否包含在线剪辑内容生产——需要把素材编排成时间线、在线编辑内容，而不是仅上传、转码、分发播放。选型阶段只判断「是否需要在线编辑」；工程如何合成、是否产出新媒资属下文待核验事项，不作为选型依据。
3. 包含在线剪辑，且工程由本栈创建或维护 → `ALIYUN::VOD::EditingProject`（用于创建云剪辑工程）；必填字段、输入绑定、下游引用与原地更新语义见[配置迁移专题](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)。
4. 工程已由控制台或其他栈管理，本栈只读标识、状态等 → `DATASOURCE::VOD::EditingProjects`，沿用[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)；`Status` 只在数据源详情列表项给出，需要状态时同样走该专题，不为读取而新建工程。
5. 本次只涉及存储接入、读取已接入存储或转码分发 → 不需要工程资源：接入自有 Bucket 用 `ALIYUN::VOD::Storage`（[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)），只读单个存储用 `DATASOURCE::VOD::Storage`、一次列举多个用 `DATASOURCE::VOD::Storages`（[存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
6. 同类广电/新闻内容库但本次只做上传、转码、分发播放 → 本次不建工程，按存储与媒资链路选择；后续确需在线剪辑生产时再评估引入（理由见下节）。

## 不构成创建工程的理由

- **「点播支持在线剪辑」**：产品具备该能力不等于本次需求要在线剪辑生产，只做上传、转码、分发播放的内容库不需要工程。
- **已接入点播存储**：存储是媒资落点，工程是内容生产对象；已有 `ALIYUN::VOD::Storage` 或存储数据源都不蕴含创建工程的需求。
- **需要转码、分发加速**：转码与分发是点播链路能力，不依赖云剪辑工程，不要为转码分发需求误建工程。
- **业务属于广电传媒行业**：官方把在线剪辑与高清转码、安全管理并列为该场景的能力，是否建工程仍看本次需求是否含在线剪辑内容生产，不按行业标签默认启用。

## 依赖与待核验边界

- 官方资源页未声明工程对存储接入资源的必填依赖；是否接入存储取决于媒资落点与处理链路，见存储选型与接入专题，不把「工程要引用素材」推断成必须先由栈接入存储。
- **素材前提**（时间线引用的素材是否须先上传/注册/转码）、**合成提交**（工程如何提交合成、产出新媒资）、**删除影响**（删除或替换工程时云端工程与素材的去留）：现有官方摘录均未证实，标注待核验，不作能力承诺。核对入口：[点播产品文档](https://help.aliyun.com/zh/vod/)、官方资源页与 `GetResourceType` schema，必要时先在测试栈验证；工程本体的删除/替换边界见[配置迁移专题](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)的「删除/替换与素材链路的证据边界」。
- 只读查询不接管工程生命周期；工程字段、返回属性与查询刷新语义分别在配置迁移与查询专题，本页不重复。

## 容易踩的坑

- **为读取已有工程而新建工程**：只读场景用数据源，创建资源会新建工程并接管生命周期。
- **把工程当存储/转码资源**：工程负责在线编辑内容生产，输入与返回属性同存储、转码资源不可互相补位。
- **据摘录承诺素材/合成/删除行为**：未证实事项先核验，不在选型阶段当作既定能力。
