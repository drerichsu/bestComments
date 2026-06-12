var allCommentArray = [];
var commentReports = "";
var heartSymbol = "&#9825;";
var minLikes = 0;
var articleDate = document.querySelector("time").innerText;

var openHidden = setInterval(function (e) {
    const loadMoreButtons = Array.from(
        document.querySelectorAll("button")
    ).filter(btn => btn.textContent.trim() === "Load More");

    if (loadMoreButtons.length > 0) {
        loadMoreButtons.forEach(function (n) {
            n.click();
        });
        console.log("Revealing hidden comments...");
    } else {
        clearInterval(openHidden);
        console.log("...done.");

        document.querySelectorAll('.commenter-publication').forEach(e => e.remove());
        document.querySelectorAll('.comment-publication-name-separator').forEach(e => e.remove());
        document.querySelectorAll('.edited-indicator').forEach(e => e.remove());

        var allComments = Array.prototype.slice.call(
            document.querySelectorAll(".comment-content")
        );

        for (let index = 0; index < allComments.length; index++) {
            const element = allComments[index];
            var commentHash = {};
            if (element.querySelector(".like-count")) {
                var likeText = element.querySelector(".like-count").innerText;
                if (likeText.match(/(\d+)/) === null) {
                    likeText = 0;
                } else {
                    likeText = parseInt(likeText.match(/(\d+)/)[0]);
                }
                commentHash.likes = likeText;
                console.log(commentHash);
                if (element.querySelector(".comment-body") != null) {
                    commentHash.author = element.querySelector(".link-LIBpto").innerHTML;
                    var commentText = element.querySelector(".comment-body").innerHTML;
                    commentHash.text = commentText.replace("Expand full comment", "");
                    commentHash.authorLike = "";
                    if (element.querySelector(".highlight") !== null) {
                        commentHash.authorLike = element.querySelector(".highlight").innerText;
                    }
                    console.log(commentHash);
                    allCommentArray.push(commentHash);
                }
            }
        }

        allCommentArray.sort(function (a, b) {
            return b.likes - a.likes;
        });

        var authorLikeReports = "";
        allCommentArray.forEach(function (comment) {
            var commentPresentation = "<li>" + comment.author
                + " (" + comment.likes + " " + heartSymbol + ")"
                + ": " + comment.text + "</li>";
            if (minLikes < comment.likes) {
                commentReports = commentReports + commentPresentation;
            }
            console.log(comment.authorLike);
            if (comment.authorLike.search("Apricot") !== -1) {
                authorLikeReports = authorLikeReports + commentPresentation;
            }
        });

        var hashtagMap = {};
        allCommentArray.forEach(function (comment) {
            var strippedText = comment.text.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
            var hashtags = strippedText.match(/#\w+/g);
            if (hashtags) {
                var seen = {};
                hashtags.forEach(function (tag) {
                    var normalized = tag.toUpperCase();
                    if (!seen[normalized]) {
                        seen[normalized] = true;
                        if (!hashtagMap[normalized]) {
                            hashtagMap[normalized] = [];
                        }
                        hashtagMap[normalized].push(comment);
                    }
                });
            }
        });

        var hashtagReports = "";
        Object.keys(hashtagMap).sort().forEach(function (tag) {
            var count = hashtagMap[tag].length;
            hashtagReports += "<h4>" + tag + " (" + count + " comment" + (count > 1 ? "s" : "") + ")</h4><ul>";
            hashtagMap[tag].forEach(function (comment) {
                hashtagReports += "<li>" + comment.author
                    + " (" + comment.likes + " " + heartSymbol + ")"
                    + ": " + comment.text + "</li>";
            });
            hashtagReports += "</ul>";
        });

        var articleInfo = "<h3>" + document.querySelector("h1.post-title").innerHTML + " &mdash; " + articleDate + "</h3>"
            + document.querySelector("div.body").innerHTML;

        var x = window.open();
        x.document.open();
        x.document.write("<html><head></head><body>"
            + articleInfo + "<ul>" + commentReports + "</ul><hr>"
            + "<h3>Liked By Apricot</h3>" + "<ul>" + authorLikeReports + "</ul><hr>"
            + "<h3>Hashtags</h3>" + hashtagReports + "<hr>"
            + "</body>");
    }
}, 200);

// Bookmarklet v8
javascript:var%20allCommentArray%20%3D%20%5B%5D%3B%20var%20commentReports%20%3D%20%22%22%3B%20var%20heartSymbol%20%3D%20%22%26%239825%3B%22%3B%20var%20minLikes%20%3D%200%3B%20var%20articleDate%20%3D%20document.querySelector(%22time%22).innerText%3B%20var%20openHidden%20%3D%20setInterval(function%20(e)%20%7B%20const%20loadMoreButtons%20%3D%20Array.from(%20document.querySelectorAll(%22button%22)%20).filter(btn%20%3D%3E%20btn.textContent.trim()%20%3D%3D%3D%20%22Load%20More%22)%3B%20if%20(loadMoreButtons.length%20%3E%200)%20%7B%20loadMoreButtons.forEach(function%20(n)%20%7B%20n.click()%3B%20%7D)%3B%20console.log(%22Revealing%20hidden%20comments...%22)%3B%20%7D%20else%20%7B%20clearInterval(openHidden)%3B%20console.log(%22...done.%22)%3B%20document.querySelectorAll('.commenter-publication').forEach(e%20%3D%3E%20e.remove())%3B%20document.querySelectorAll('.comment-publication-name-separator').forEach(e%20%3D%3E%20e.remove())%3B%20document.querySelectorAll('.edited-indicator').forEach(e%20%3D%3E%20e.remove())%3B%20var%20allComments%20%3D%20Array.prototype.slice.call(%20document.querySelectorAll(%22.comment-content%22)%20)%3B%20for%20(let%20index%20%3D%200%3B%20index%20%3C%20allComments.length%3B%20index%2B%2B)%20%7B%20const%20element%20%3D%20allComments%5Bindex%5D%3B%20var%20commentHash%20%3D%20%7B%7D%3B%20if%20(element.querySelector(%22.like-count%22))%20%7B%20var%20likeText%20%3D%20element.querySelector(%22.like-count%22).innerText%3B%20if%20(likeText.match(%2F(%5Cd%2B)%2F)%20%3D%3D%3D%20null)%20%7B%20likeText%20%3D%200%3B%20%7D%20else%20%7B%20likeText%20%3D%20parseInt(likeText.match(%2F(%5Cd%2B)%2F)%5B0%5D)%3B%20%7D%20commentHash.likes%20%3D%20likeText%3B%20console.log(commentHash)%3B%20if%20(element.querySelector(%22.comment-body%22)%20!%3D%20null)%20%7B%20commentHash.author%20%3D%20element.querySelector(%22.link-LIBpto%22).innerHTML%3B%20var%20commentText%20%3D%20element.querySelector(%22.comment-body%22).innerHTML%3B%20commentHash.text%20%3D%20commentText.replace(%22Expand%20full%20comment%22%2C%20%22%22)%3B%20commentHash.authorLike%20%3D%20%22%22%3B%20if%20(element.querySelector(%22.highlight%22)%20!%3D%3D%20null)%20%7B%20commentHash.authorLike%20%3D%20element.querySelector(%22.highlight%22).innerText%3B%20%7D%20console.log(commentHash)%3B%20allCommentArray.push(commentHash)%3B%20%7D%20%7D%20%7D%20allCommentArray.sort(function%20(a%2C%20b)%20%7B%20return%20b.likes%20-%20a.likes%3B%20%7D)%3B%20var%20authorLikeReports%20%3D%20%22%22%3B%20allCommentArray.forEach(function%20(comment)%20%7B%20var%20commentPresentation%20%3D%20%22%3Cli%3E%22%20%2B%20comment.author%20%2B%20%22%20(%22%20%2B%20comment.likes%20%2B%20%22%20%22%20%2B%20heartSymbol%20%2B%20%22)%22%20%2B%20%22%3A%20%22%20%2B%20comment.text%20%2B%20%22%3C%2Fli%3E%22%3B%20if%20(minLikes%20%3C%20comment.likes)%20%7B%20commentReports%20%3D%20commentReports%20%2B%20commentPresentation%3B%20%7D%20console.log(comment.authorLike)%3B%20if%20(comment.authorLike.search(%22Apricot%22)%20!%3D%3D%20-1)%20%7B%20authorLikeReports%20%3D%20authorLikeReports%20%2B%20commentPresentation%3B%20%7D%20%7D)%3B%20var%20hashtagMap%20%3D%20%7B%7D%3B%20allCommentArray.forEach(function%20(comment)%20%7B%20var%20strippedText%20%3D%20comment.text.replace(%2F%3C%5B%5E%3E%5D%2B%3E%2Fg%2C%20%22%20%22).replace(%2F%5Cs%2B%2Fg%2C%20%22%20%22).trim()%3B%20var%20hashtags%20%3D%20strippedText.match(%2F%23%5Cw%2B%2Fg)%3B%20if%20(hashtags)%20%7B%20var%20seen%20%3D%20%7B%7D%3B%20hashtags.forEach(function%20(tag)%20%7B%20var%20normalized%20%3D%20tag.toUpperCase()%3B%20if%20(!seen%5Bnormalized%5D)%20%7B%20seen%5Bnormalized%5D%20%3D%20true%3B%20if%20(!hashtagMap%5Bnormalized%5D)%20%7B%20hashtagMap%5Bnormalized%5D%20%3D%20%5B%5D%3B%20%7D%20hashtagMap%5Bnormalized%5D.push(comment)%3B%20%7D%20%7D)%3B%20%7D%20%7D)%3B%20var%20hashtagReports%20%3D%20%22%22%3B%20Object.keys(hashtagMap).sort().forEach(function%20(tag)%20%7B%20var%20count%20%3D%20hashtagMap%5Btag%5D.length%3B%20hashtagReports%20%2B%3D%20%22%3Ch4%3E%22%20%2B%20tag%20%2B%20%22%20(%22%20%2B%20count%20%2B%20%22%20comment%22%20%2B%20(count%20%3E%201%20%3F%20%22s%22%20%3A%20%22%22)%20%2B%20%22)%3C%2Fh4%3E%3Cul%3E%22%3B%20hashtagMap%5Btag%5D.forEach(function%20(comment)%20%7B%20hashtagReports%20%2B%3D%20%22%3Cli%3E%22%20%2B%20comment.author%20%2B%20%22%20(%22%20%2B%20comment.likes%20%2B%20%22%20%22%20%2B%20heartSymbol%20%2B%20%22)%22%20%2B%20%22%3A%20%22%20%2B%20comment.text%20%2B%20%22%3C%2Fli%3E%22%3B%20%7D)%3B%20hashtagReports%20%2B%3D%20%22%3C%2Ful%3E%22%3B%20%7D)%3B%20var%20articleInfo%20%3D%20%22%3Ch3%3E%22%20%2B%20document.querySelector(%22h1.post-title%22).innerHTML%20%2B%20%22%20%26mdash%3B%20%22%20%2B%20articleDate%20%2B%20%22%3C%2Fh3%3E%22%20%2B%20document.querySelector(%22div.body%22).innerHTML%3B%20var%20x%20%3D%20window.open()%3B%20x.document.open()%3B%20x.document.write(%22%3Chtml%3E%3Chead%3E%3C%2Fhead%3E%3Cbody%3E%22%20%2B%20articleInfo%20%2B%20%22%3Cul%3E%22%20%2B%20commentReports%20%2B%20%22%3C%2Ful%3E%3Chr%3E%22%20%2B%20%22%3Ch3%3ELiked%20By%20Apricot%3C%2Fh3%3E%22%20%2B%20%22%3Cul%3E%22%20%2B%20authorLikeReports%20%2B%20%22%3C%2Ful%3E%3Chr%3E%22%20%2B%20%22%3Ch3%3EHashtags%3C%2Fh3%3E%22%20%2B%20hashtagReports%20%2B%20%22%3Chr%3E%22%20%2B%20%22%3C%2Fbody%3E%22)%3B%20%7D%20%7D%2C%20200)%3B
